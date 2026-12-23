"""Demo-only messaging, payment, calendar, and document tools for PG-03."""
import json
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "rent_demo.json"
DEFAULT_OUTBOX = Path(__file__).resolve().parents[2] / "data" / "message_outbox.json"
DEFAULT_CALENDAR = Path(__file__).resolve().parents[2] / "data" / "calendar_events.json"


def _read(path, default):
    p = Path(path)
    if not p.exists():
        return default
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def _write(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
    tmp.replace(p)


def _data(path=None):
    p = Path(path) if path else DEFAULT_DATA
    if not p.exists():
        raise FileNotFoundError(f"Rent dataset not found: {p}")
    data = _read(p, {})
    for key in ("tenants", "properties", "rent_records", "payments"):
        if not isinstance(data.get(key, []), list):
            raise ValueError(f"{key} must be a list")
    return data


def _rent(data, rent_id):
    return next((r for r in data["rent_records"] if r.get("rent_id") == rent_id), None)


def draft_rent_reminder(rent_id, data_path=None):
    """Create a reminder draft only; never sends it."""
    data = _data(data_path)
    rent = _rent(data, rent_id)
    if not rent:
        return {"success": False, "message": f"Rent record {rent_id} not found"}
    tenant = next((t for t in data["tenants"] if t.get("tenant_id") == rent.get("tenant_id")), {})
    verified = sum(float(p.get("amount_paid_inr", 0)) for p in data["payments"]
                   if p.get("rent_id") == rent_id and p.get("verification_status") == "verified")
    balance = max(float(rent.get("monthly_rent_inr", 0)) - verified, 0)
    if balance == 0:
        return {"success": True, "draft_only": True, "rent_id": rent_id,
                "recipient": tenant.get("phone"), "balance_due_inr": 0,
                "message": "No reminder required; verified payments cover the rent."}
    text = (f"Hello {tenant.get('name', 'Tenant')}, ₹{balance:,.2f} is outstanding "
            f"for {rent.get('billing_month')} rent. Due date: {rent.get('due_date')}. "
            "If already paid, please share confirmation with the property manager.")
    return {"success": True, "draft_only": True, "rent_id": rent_id,
            "recipient": tenant.get("phone"), "balance_due_inr": balance, "text": text}


def send_approved_message(recipient, message, approved=False, outbox_path=None):
    """Write to a local demo outbox after approval; no external message is sent."""
    if not approved:
        return {"success": False, "sent": False, "message": "Human approval is required."}
    if not str(recipient).strip() or not str(message).strip():
        return {"success": False, "sent": False, "message": "Recipient and message are required."}
    path = Path(outbox_path) if outbox_path else DEFAULT_OUTBOX
    outbox = _read(path, [])
    if not isinstance(outbox, list):
        raise ValueError("Outbox must be a JSON list")
    item = {"message_id": "MSG-" + uuid4().hex[:12].upper(),
            "recipient": str(recipient).strip(), "message": str(message).strip(),
            "delivery_status": "simulated_sent",
            "created_at": datetime.now().astimezone().isoformat(),
            "external_delivery": False}
    outbox.append(item)
    _write(path, outbox)
    return {"success": True, "sent": True, "external_delivery": False, "message_record": item}


def record_payment_claim(rent_id, amount_paid_inr, payment_method, payment_date, data_path=None):
    """Record a tenant-reported payment as pending verification; no gateway is called."""
    if float(amount_paid_inr) <= 0:
        return {"success": False, "message": "Amount must be greater than zero."}
    try:
        date.fromisoformat(payment_date)
    except (TypeError, ValueError):
        return {"success": False, "message": "payment_date must use YYYY-MM-DD."}
    if not str(payment_method).strip():
        return {"success": False, "message": "Payment method is required."}
    path = Path(data_path) if data_path else DEFAULT_DATA
    data = _data(path)
    if not _rent(data, rent_id):
        return {"success": False, "message": f"Rent record {rent_id} not found"}
    payment = {"payment_id": "PAY-" + uuid4().hex[:12].upper(),
               "rent_id": rent_id, "amount_paid_inr": round(float(amount_paid_inr), 2),
               "payment_date": payment_date, "payment_method": payment_method.strip(),
               "verification_status": "pending", "source": "tenant_claim"}
    data["payments"].append(payment)
    _write(path, data)
    return {"success": True, "message": "Payment claim recorded; awaiting verification.",
            "payment": payment}


def get_payment_history(rent_id, data_path=None):
    data = _data(data_path)
    if not _rent(data, rent_id):
        return {"success": False, "count": 0, "payments": [], "message": "Rent record not found"}
    items = [p for p in data["payments"] if p.get("rent_id") == rent_id]
    return {"success": True, "count": len(items), "payments": items}


def schedule_rent_followup(rent_id, follow_up_date, note="Follow up on rent collection",
                           calendar_path=None, data_path=None):
    """Create a local calendar JSON event; no external calendar sync."""
    try:
        date.fromisoformat(follow_up_date)
    except (TypeError, ValueError):
        return {"success": False, "message": "follow_up_date must use YYYY-MM-DD."}
    data = _data(data_path)
    if not _rent(data, rent_id):
        return {"success": False, "message": "Rent record not found"}
    path = Path(calendar_path) if calendar_path else DEFAULT_CALENDAR
    events = _read(path, [])
    if not isinstance(events, list):
        raise ValueError("Calendar must be a JSON list")
    event = {"event_id": "EVT-" + uuid4().hex[:12].upper(), "rent_id": rent_id,
             "follow_up_date": follow_up_date, "note": note.strip() or "Follow up on rent collection",
             "status": "scheduled_locally", "external_calendar_sync": False}
    events.append(event)
    _write(path, events)
    return {"success": True, "event": event}


def list_rent_followups(follow_up_date=None, calendar_path=None):
    if follow_up_date:
        try:
            date.fromisoformat(follow_up_date)
        except ValueError:
            return {"success": False, "count": 0, "events": [],
                    "message": "follow_up_date must use YYYY-MM-DD."}
    path = Path(calendar_path) if calendar_path else DEFAULT_CALENDAR
    events = _read(path, [])
    if not isinstance(events, list):
        raise ValueError("Calendar must be a JSON list")
    selected = [e for e in events if not follow_up_date or e.get("follow_up_date") == follow_up_date]
    return {"success": True, "count": len(selected), "events": selected}


def generate_rent_statement(rent_id, data_path=None):
    """Return a demo statement; only verified payments reduce the balance."""
    data = _data(data_path)
    rent = _rent(data, rent_id)
    if not rent:
        return {"success": False, "message": "Rent record not found"}
    tenant = next((t for t in data["tenants"] if t.get("tenant_id") == rent.get("tenant_id")), {})
    verified = [p for p in data["payments"] if p.get("rent_id") == rent_id
                and p.get("verification_status") == "verified"]
    paid = sum(float(p.get("amount_paid_inr", 0)) for p in verified)
    amount = float(rent.get("monthly_rent_inr", 0))
    return {"success": True, "document_type": "rent_statement", "document_status": "generated_demo",
            "rent_id": rent_id, "tenant_name": tenant.get("name"),
            "billing_month": rent.get("billing_month"), "rent_amount_inr": amount,
            "verified_paid_inr": round(paid, 2), "balance_due_inr": round(max(amount-paid, 0), 2),
            "payment_records": verified,
            "note": "Demo statement only; not a tax invoice or proof of payment."}


def generate_payment_receipt(payment_id, data_path=None):
    """Return a demo receipt only when the payment record is verified."""
    data = _data(data_path)
    payment = next((p for p in data["payments"] if p.get("payment_id") == payment_id), None)
    if not payment:
        return {"success": False, "message": "Payment not found"}
    if payment.get("verification_status") != "verified":
        return {"success": False, "message": "Receipt requires a verified payment."}
    rent = _rent(data, payment.get("rent_id")) or {}
    tenant = next((t for t in data["tenants"] if t.get("tenant_id") == rent.get("tenant_id")), {})
    return {"success": True, "document_type": "payment_receipt", "document_status": "generated_demo",
            "payment_id": payment_id, "rent_id": payment.get("rent_id"),
            "tenant_name": tenant.get("name"), "amount_paid_inr": float(payment.get("amount_paid_inr", 0)),
            "payment_date": payment.get("payment_date"), "payment_method": payment.get("payment_method"),
            "note": "Demo receipt only; verify against the authoritative payment provider."}
