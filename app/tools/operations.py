
"""Demo-only messaging, payment, calendar, and document tools for PG-03."""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from uuid import uuid4
from app.logger import logger

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "rent_demo.json"
DEFAULT_OUTBOX = Path(__file__).resolve().parents[2] / "data" / "message_outbox.json"
DEFAULT_CALENDAR = Path(__file__).resolve().parents[2] / "data" / "calendar_events.json"

CENT = Decimal("0.01")


# ---------------------------------------------------------
# Financial validation helpers
# ---------------------------------------------------------

def _money(value, field_name="amount"):
    """Convert a value to a finite, non-negative Decimal with 2 decimal places."""

    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be a valid monetary amount.")

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid monetary amount.")

    if not amount.is_finite():
        raise ValueError(f"{field_name} must be finite.")

    if amount < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _money_number(value):
    """Convert Decimal to a JSON-compatible number at the storage boundary."""
    return float(value)


def _valid_date(value, field_name):
    """Validate a date strictly in YYYY-MM-DD format."""

    if not isinstance(value, str):
        raise ValueError(f"{field_name} must use YYYY-MM-DD.")

    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field_name} must use YYYY-MM-DD.")

    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD.")

    return parsed


# ---------------------------------------------------------
# JSON helpers
# ---------------------------------------------------------

def _read(path, default):
    p = Path(path)

    if not p.exists():
        logger.warning("File not found: %s", p.name)
        return default

    try:
        with p.open(encoding="utf-8") as f:
            return json.load(f)

    except json.JSONDecodeError:
        logger.exception("Invalid JSON file: %s", p.name)
        raise

    except OSError:
        logger.exception("Unable to read file: %s", p.name)
        raise

def _write(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)

    tmp = p.with_suffix(p.suffix + ".tmp")

    try:
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(value, f, indent=2, ensure_ascii=False)

        tmp.replace(p)
        logger.info("Successfully updated file: %s", p.name)

    except OSError:
        logger.exception("Unable to write file: %s", p.name)

        if tmp.exists():
            tmp.unlink(missing_ok=True)

        raise

def _data(path=None):
    p = Path(path) if path else DEFAULT_DATA

    if not p.exists():
        raise FileNotFoundError(f"Rent dataset not found: {p}")

    data = _read(p, {})

    if not isinstance(data, dict):
        raise ValueError("Rent dataset must be a JSON object.")

    for key in ("tenants", "properties", "rent_records", "payments"):
        if not isinstance(data.get(key, []), list):
            raise ValueError(f"{key} must be a list")

    return data


def _rent(data, rent_id):
    return next(
        (r for r in data["rent_records"] if r.get("rent_id") == rent_id),
        None,
    )


def _verified_payments(data, rent_id):
    """Return verified payment records only."""

    return [
        p for p in data["payments"]
        if p.get("rent_id") == rent_id
        and p.get("verification_status") == "verified"
    ]


def _verified_total(data, rent_id):
    """Calculate verified payments using Decimal arithmetic."""

    total = Decimal("0.00")

    for payment in _verified_payments(data, rent_id):
        total += _money(
            payment.get("amount_paid_inr", 0),
            "verified payment amount",
        )

    return total.quantize(CENT, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------
# Rent reminder
# ---------------------------------------------------------

def draft_rent_reminder(rent_id, data_path=None):
    """Create a reminder draft only; never sends it."""

    data = _data(data_path)
    rent = _rent(data, rent_id)

    if not rent:
        return {
            "success": False,
            "message": f"Rent record {rent_id} not found",
        }

    tenant = next(
        (
            t for t in data["tenants"]
            if t.get("tenant_id") == rent.get("tenant_id")
        ),
        {},
    )

    rent_amount = _money(
        rent.get("monthly_rent_inr", 0),
        "monthly rent",
    )

    verified = _verified_total(data, rent_id)
    balance = max(rent_amount - verified, Decimal("0.00"))

    if balance == 0:
        return {
            "success": True,
            "draft_only": True,
            "rent_id": rent_id,
            "recipient": tenant.get("phone"),
            "balance_due_inr": 0.0,
            "message": (
                "No reminder required; verified payments cover the rent."
            ),
        }

    text = (
        f"Hello {tenant.get('name', 'Tenant')}, "
        f"₹{balance:,.2f} is outstanding "
        f"for {rent.get('billing_month')} rent. "
        f"Due date: {rent.get('due_date')}. "
        "If already paid, please share confirmation "
        "with the property manager."
    )

    return {
        "success": True,
        "draft_only": True,
        "rent_id": rent_id,
        "recipient": tenant.get("phone"),
        "balance_due_inr": _money_number(balance),
        "text": text,
    }



# ---------------------------------------------------------
# Approved messaging
# ---------------------------------------------------------

def send_approved_message(
    recipient,
    message,
    approved=False,
    outbox_path=None,
):
    """Write to a local demo outbox after approval; no external message is sent."""

    if approved is not True:
        logger.warning("Message rejected: human approval missing")
        return {
            "success": False,
            "sent": False,
            "message": "Human approval is required.",
        }

    if not isinstance(recipient, str) or not recipient.strip():
        logger.warning("Message rejected: invalid recipient")
        return {
            "success": False,
            "sent": False,
            "message": "A valid recipient is required.",
        }

    if not isinstance(message, str) or not message.strip():
        logger.warning("Message rejected: empty message")
        return {
            "success": False,
            "sent": False,
            "message": "A valid message is required.",
        }

    path = Path(outbox_path) if outbox_path else DEFAULT_OUTBOX
    outbox = _read(path, [])

    if not isinstance(outbox, list):
        logger.error("Message outbox has an invalid structure")
        raise ValueError("Outbox must be a JSON list")

    item = {
        "message_id": "MSG-" + uuid4().hex[:12].upper(),
        "recipient": recipient.strip(),
        "message": message.strip(),
        "delivery_status": "simulated_sent",
        "created_at": datetime.now().astimezone().isoformat(),
        "external_delivery": False,
    }

    outbox.append(item)
    _write(path, outbox)

    logger.info("Demo message recorded successfully")

    return {
        "success": True,
        "sent": True,
        "external_delivery": False,
        "message_record": item,
    }



# ---------------------------------------------------------
# Payment claim
# ---------------------------------------------------------

def record_payment_claim(
    rent_id,
    amount_paid_inr,
    payment_method,
    payment_date,
    data_path=None,
):
    """Record a tenant-reported payment as pending verification."""

    try:
        amount = _money(amount_paid_inr, "amount_paid_inr")

        if amount <= 0:
            logger.warning("Payment claim rejected: amount must be positive")
            return {
                "success": False,
                "message": "Amount must be greater than zero.",
            }

        _valid_date(payment_date, "payment_date")

    except ValueError as exc:
        logger.warning("Payment claim rejected: invalid input")
        return {
            "success": False,
            "message": str(exc),
        }

    if not isinstance(payment_method, str) or not payment_method.strip():
        logger.warning("Payment claim rejected: invalid payment method")
        return {
            "success": False,
            "message": "A valid payment method is required.",
        }

    if not isinstance(rent_id, str) or not rent_id.strip():
        logger.warning("Payment claim rejected: invalid rent ID")
        return {
            "success": False,
            "message": "A valid rent record ID is required.",
        }

    logger.info("Processing payment claim for rent_id=%s", rent_id)

    path = Path(data_path) if data_path else DEFAULT_DATA
    data = _data(path)

    if not _rent(data, rent_id):
        logger.warning("Payment claim rejected: rent record not found")
        return {
            "success": False,
            "message": f"Rent record {rent_id} not found",
        }

    payment = {
        "payment_id": "PAY-" + uuid4().hex[:12].upper(),
        "rent_id": rent_id,
        "amount_paid_inr": _money_number(amount),
        "payment_date": payment_date,
        "payment_method": payment_method.strip(),
        "verification_status": "pending",
        "source": "tenant_claim",
    }

    data["payments"].append(payment)
    _write(path, data)

    logger.info("Payment claim recorded successfully: %s", payment["payment_id"])

    return {
        "success": True,
        "message": "Payment claim recorded; awaiting verification.",
        "payment": payment,
    }


# ---------------------------------------------------------
# Payment history
# ---------------------------------------------------------

def get_payment_history(rent_id, data_path=None):
    data = _data(data_path)

    if not _rent(data, rent_id):
        return {
            "success": False,
            "count": 0,
            "payments": [],
            "message": "Rent record not found",
        }

    items = [
        p for p in data["payments"]
        if p.get("rent_id") == rent_id
    ]

    return {
        "success": True,
        "count": len(items),
        "payments": items,
    }


# ---------------------------------------------------------
# Local follow-up calendar
# ---------------------------------------------------------


# ---------------------------------------------------------
# Local follow-up calendar
# ---------------------------------------------------------

def schedule_rent_followup(
    rent_id,
    follow_up_date,
    note="Follow up on rent collection",
    calendar_path=None,
    data_path=None,
):
    """Create a local calendar JSON event; no external calendar sync."""

    try:
        _valid_date(follow_up_date, "follow_up_date")
    except ValueError as exc:
        logger.warning("Follow-up rejected: invalid date")
        return {
            "success": False,
            "message": str(exc),
        }

    if not isinstance(note, str):
        logger.warning("Follow-up rejected: note must be text")
        return {
            "success": False,
            "message": "Note must be text.",
        }

    data = _data(data_path)

    if not _rent(data, rent_id):
        logger.warning("Follow-up rejected: rent record not found")
        return {
            "success": False,
            "message": "Rent record not found",
        }

    path = Path(calendar_path) if calendar_path else DEFAULT_CALENDAR
    events = _read(path, [])

    if not isinstance(events, list):
        logger.error("Calendar file has an invalid structure")
        raise ValueError("Calendar must be a JSON list")

    event = {
        "event_id": "EVT-" + uuid4().hex[:12].upper(),
        "rent_id": rent_id,
        "follow_up_date": follow_up_date,
        "note": note.strip() or "Follow up on rent collection",
        "status": "scheduled_locally",
        "external_calendar_sync": False,
    }

    events.append(event)
    _write(path, events)

    logger.info(
        "Follow-up scheduled successfully for rent_id=%s",
        rent_id,
    )

    return {
        "success": True,
        "event": event,
    }


def list_rent_followups(follow_up_date=None, calendar_path=None):
    if follow_up_date is not None:
        try:
            _valid_date(follow_up_date, "follow_up_date")
        except ValueError as exc:
            logger.warning("Follow-up listing rejected: invalid date")
            return {
                "success": False,
                "count": 0,
                "events": [],
                "message": str(exc),
            }

    path = Path(calendar_path) if calendar_path else DEFAULT_CALENDAR
    events = _read(path, [])

    if not isinstance(events, list):
        logger.error("Calendar file has an invalid structure")
        raise ValueError("Calendar must be a JSON list")

    selected = [
        e for e in events
        if not follow_up_date
        or e.get("follow_up_date") == follow_up_date
    ]

    logger.info("Retrieved %s follow-up events", len(selected))

    return {
        "success": True,
        "count": len(selected),
        "events": selected,
    }


# ---------------------------------------------------------
# Rent statement
# ---------------------------------------------------------

def generate_rent_statement(rent_id, data_path=None):
    """Return a demo statement; only verified payments reduce the balance."""

    data = _data(data_path)
    rent = _rent(data, rent_id)

    if not rent:
        return {
            "success": False,
            "message": "Rent record not found",
        }

    tenant = next(
        (
            t for t in data["tenants"]
            if t.get("tenant_id") == rent.get("tenant_id")
        ),
        {},
    )

    verified = _verified_payments(data, rent_id)
    paid = _verified_total(data, rent_id)

    amount = _money(
        rent.get("monthly_rent_inr", 0),
        "monthly rent",
    )

    balance = max(amount - paid, Decimal("0.00"))

    return {
        "success": True,
        "document_type": "rent_statement",
        "document_status": "generated_demo",
        "rent_id": rent_id,
        "tenant_name": tenant.get("name"),
        "billing_month": rent.get("billing_month"),
        "rent_amount_inr": _money_number(amount),
        "verified_paid_inr": _money_number(paid),
        "balance_due_inr": _money_number(balance),
        "payment_records": verified,
        "note": (
            "Demo statement only; not a tax invoice or proof of payment."
        ),
    }


# ---------------------------------------------------------
# Payment receipt
# ---------------------------------------------------------

def generate_payment_receipt(payment_id, data_path=None):
    """Return a demo receipt only when the payment record is verified."""

    data = _data(data_path)

    payment = next(
        (
            p for p in data["payments"]
            if p.get("payment_id") == payment_id
        ),
        None,
    )

    if not payment:
        return {
            "success": False,
            "message": "Payment not found",
        }

    if payment.get("verification_status") != "verified":
        return {
            "success": False,
            "message": "Receipt requires a verified payment.",
        }

    rent = _rent(data, payment.get("rent_id")) or {}

    tenant = next(
        (
            t for t in data["tenants"]
            if t.get("tenant_id") == rent.get("tenant_id")
        ),
        {},
    )

    amount = _money(
        payment.get("amount_paid_inr", 0),
        "payment amount",
    )

    return {
        "success": True,
        "document_type": "payment_receipt",
        "document_status": "generated_demo",
        "payment_id": payment_id,
        "rent_id": payment.get("rent_id"),
        "tenant_name": tenant.get("name"),
        "amount_paid_inr": _money_number(amount),
        "payment_date": payment.get("payment_date"),
        "payment_method": payment.get("payment_method"),
        "note": (
            "Demo receipt only; verify against the authoritative payment provider."
        ),
    }
