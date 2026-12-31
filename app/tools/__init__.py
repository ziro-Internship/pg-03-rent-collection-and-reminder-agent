"""Complete LangChain tool registry for PG-03 Rent Collection Agent."""

from langchain_core.tools import tool
from app.client_config import get_client_data_path
from app.tools.knowledge_base import retrieve_documents

# Original demonstration tools (backward compatibility)
from app.tools.example_tool import lookup_record, send_message

# Read-only rent lookup functions
from app.tools.rent_lookup import (
    lookup_tenant as _lookup_tenant,
    search_rent_records as _search_rent_records,
)

# Rent operations
from app.tools.operations import (
    draft_rent_reminder as _draft_rent_reminder,
    send_approved_message as _send_approved_message,
    record_payment_claim as _record_payment_claim,
    get_payment_history as _get_payment_history,
    schedule_rent_followup as _schedule_rent_followup,
    list_rent_followups as _list_rent_followups,
    generate_rent_statement as _generate_rent_statement,
    generate_payment_receipt as _generate_payment_receipt,
)


# --------------------------------------------------
# 1. TENANT AND RENT LOOKUP TOOLS
# --------------------------------------------------

@tool
def lookup_tenant(query: str) -> dict:
    """Find tenants using tenant ID, name, phone, email, city, or room number."""
    return _lookup_tenant(
        query,
        data_path=get_client_data_path(),
    )


@tool
def search_rent_records(
    query: str = "",
    billing_month: str = "",
    payment_status: str = "",
) -> dict:
    """Search rent records by tenant, rent ID, property, month, or payment status."""
    return _search_rent_records(
        query=query,
        billing_month=billing_month or None,
        payment_status=payment_status or None,
        data_path=get_client_data_path(),
    )


# --------------------------------------------------
# 2. REMINDER TOOL
# --------------------------------------------------

@tool
def draft_rent_reminder(rent_id: str) -> dict:
    """Prepare a rent reminder draft. Does not send any message."""
    return _draft_rent_reminder(
        rent_id,
        data_path=get_client_data_path(),
    )


# --------------------------------------------------
# 3. MESSAGE TOOL
# --------------------------------------------------

@tool
def send_approved_message(recipient: str, message: str) -> dict:
    """Save a message to the local demo outbox after human approval."""
    return _send_approved_message(
        recipient=recipient,
        message=message,
        approved=True,
    )


# --------------------------------------------------
# 4. PAYMENT TOOLS
# --------------------------------------------------

@tool
def record_payment_claim(
    rent_id: str,
    amount_paid_inr: float,
    payment_method: str,
    payment_date: str,
) -> dict:
    """Record a tenant-reported payment as pending verification."""
    return _record_payment_claim(
        rent_id=rent_id,
        amount_paid_inr=amount_paid_inr,
        payment_method=payment_method,
        payment_date=payment_date,
        data_path=get_client_data_path(),
    )


@tool
def get_payment_history(rent_id: str) -> dict:
    """Retrieve payment history for a rent record."""
    return _get_payment_history(
        rent_id,
        data_path=get_client_data_path(),
    )


# --------------------------------------------------
# 5. CALENDAR TOOLS
# --------------------------------------------------

@tool
def schedule_rent_followup(
    rent_id: str,
    follow_up_date: str,
    note: str = "Follow up on rent collection",
) -> dict:
    """Schedule a local demo rent follow-up event."""
    return _schedule_rent_followup(
        rent_id=rent_id,
        follow_up_date=follow_up_date,
        note=note,
        data_path=get_client_data_path(),
    )


@tool
def list_rent_followups(follow_up_date: str = "") -> dict:
    """List scheduled rent follow-ups, optionally filtered by date."""
    return _list_rent_followups(
        follow_up_date or None
    )


# --------------------------------------------------
# 6. DOCUMENT TOOLS
# --------------------------------------------------

@tool
def generate_rent_statement(rent_id: str) -> dict:
    """Generate a demo rent statement using verified payments only."""
    return _generate_rent_statement(
        rent_id,
        data_path=get_client_data_path(),
    )


@tool
def generate_payment_receipt(payment_id: str) -> dict:
    """Generate a demo payment receipt only for verified payments."""
    return _generate_payment_receipt(
        payment_id,
        data_path=get_client_data_path(),
    )


# --------------------------------------------------
# 7. KNOWLEDGE BASE RETRIEVAL
# --------------------------------------------------

@tool
def retrieve_knowledge(query: str) -> dict:
    """Search rent policies, payment policies, and tenant FAQ documents."""
    return retrieve_documents(query)


# --------------------------------------------------
# 8. COMPLETE TOOL REGISTRY
# --------------------------------------------------

TOOLS = [
    # Original demonstration tools
    lookup_record,
    send_message,

    # Tenant and rent lookup
    lookup_tenant,
    search_rent_records,

    # Reminders
    draft_rent_reminder,

    # Messaging
    send_approved_message,

    # Payments
    record_payment_claim,
    get_payment_history,

    # Calendar
    schedule_rent_followup,
    list_rent_followups,

    # Documents
    generate_rent_statement,
    generate_payment_receipt,

    # Knowledge retrieval
    retrieve_knowledge,
]


# --------------------------------------------------
# 9. HUMAN APPROVAL REQUIREMENTS
# --------------------------------------------------

NEEDS_APPROVAL = {
    "send_message",
    "send_approved_message",
    "record_payment_claim",
    "schedule_rent_followup",
}