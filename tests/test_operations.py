import json
import pytest

from app.tools.operations import (
    draft_rent_reminder, send_approved_message, record_payment_claim,
    get_payment_history, schedule_rent_followup, list_rent_followups,
    generate_rent_statement, generate_payment_receipt,
)


@pytest.fixture
def dataset(tmp_path):
    content = {
        "properties": [{"property_id": "PG001", "property_name": "Lakeview PG",
                        "area": "Kukatpally", "city": "Hyderabad"}],
        "tenants": [{"tenant_id": "TEN0001", "name": "Ananya Reddy",
                     "phone": "+91-9000000001", "property_id": "PG001"}],
        "rent_records": [{"rent_id": "RENT00001", "tenant_id": "TEN0001",
                          "property_id": "PG001", "billing_month": "2026-12",
                          "monthly_rent_inr": 8000, "due_date": "2026-12-05",
                          "payment_status": "partial"}],
        "payments": [
            {"payment_id": "PAY00001", "rent_id": "RENT00001", "amount_paid_inr": 3000,
             "payment_date": "2026-12-03", "payment_method": "UPI", "verification_status": "verified"},
            {"payment_id": "PAY00002", "rent_id": "RENT00001", "amount_paid_inr": 500,
             "payment_date": "2026-12-04", "payment_method": "Cash", "verification_status": "pending"}
        ]}
    path = tmp_path / "rent_demo.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


def test_draft_reminder_only(dataset):
    result = draft_rent_reminder("RENT00001", dataset)
    assert result["success"] and result["draft_only"]
    assert result["balance_due_inr"] == 5000
    assert "Ananya" in result["text"]


def test_message_requires_approval(tmp_path):
    path = tmp_path / "outbox.json"
    result = send_approved_message("9000000001", "Rent reminder", outbox_path=path)
    assert not result["success"] and not result["sent"]
    assert not path.exists()


def test_approved_message_written_to_local_outbox(tmp_path):
    path = tmp_path / "outbox.json"
    result = send_approved_message("9000000001", "Rent reminder", approved=True, outbox_path=path)
    assert result["success"] and result["external_delivery"] is False
    assert json.loads(path.read_text(encoding="utf-8"))[0]["delivery_status"] == "simulated_sent"


def test_payment_claim_remains_pending(dataset):
    result = record_payment_claim("RENT00001", 1200, "UPI", "2026-12-10", dataset)
    assert result["success"]
    assert result["payment"]["verification_status"] == "pending"
    assert get_payment_history("RENT00001", dataset)["count"] == 3


def test_payment_claim_validates_inputs(dataset):
    assert not record_payment_claim("RENT00001", 0, "UPI", "2026-12-10", dataset)["success"]
    assert not record_payment_claim("RENT00001", 100, "UPI", "10-12-2026", dataset)["success"]


def test_calendar_event_saved_and_listed(dataset, tmp_path):
    calendar = tmp_path / "calendar.json"
    result = schedule_rent_followup("RENT00001", "2026-12-28", "Call tenant",
                                    calendar_path=calendar, data_path=dataset)
    assert result["success"] and result["event"]["external_calendar_sync"] is False
    listed = list_rent_followups("2026-12-28", calendar)
    assert listed["count"] == 1
    assert listed["events"][0]["note"] == "Call tenant"


def test_calendar_rejects_invalid_date(dataset, tmp_path):
    result = schedule_rent_followup("RENT00001", "28-12-2026",
                                    calendar_path=tmp_path / "calendar.json", data_path=dataset)
    assert not result["success"]


def test_statement_uses_verified_payments_only(dataset):
    result = generate_rent_statement("RENT00001", dataset)
    assert result["success"]
    assert result["verified_paid_inr"] == 3000
    assert result["balance_due_inr"] == 5000
    assert len(result["payment_records"]) == 1


def test_receipt_rejected_for_pending_payment(dataset):
    assert not generate_payment_receipt("PAY00002", dataset)["success"]


def test_receipt_created_for_verified_payment(dataset):
    result = generate_payment_receipt("PAY00001", dataset)
    assert result["success"]
    assert result["amount_paid_inr"] == 3000
    assert result["document_type"] == "payment_receipt"

# -----------------------------------------
# Day 13: Edge-case and reliability tests
# -----------------------------------------

@pytest.mark.parametrize(
    "amount",
    [
        0,
        -100,
        "abc",
        "NaN",
        "Infinity",
        True,
        None,
    ],
)
def test_payment_claim_rejects_invalid_amounts(dataset, amount):
    result = record_payment_claim(
        "RENT00001", amount, "UPI", "2026-12-10", dataset
    )
    assert result["success"] is False


@pytest.mark.parametrize(
    "payment_method",
    ["", "   ", None],
)
def test_payment_claim_rejects_empty_payment_methods(dataset, payment_method):
    result = record_payment_claim(
        "RENT00001", 1000, payment_method, "2026-12-10", dataset
    )
    assert result["success"] is False


@pytest.mark.parametrize(
    "payment_date",
    [
        "10-12-2026",
        "2026/12/10",
        "invalid-date",
        "",
    ],
)
def test_payment_claim_rejects_invalid_dates(dataset, payment_date):
    result = record_payment_claim(
        "RENT00001", 1000, "UPI", payment_date, dataset
    )
    assert result["success"] is False


def test_payment_claim_rejects_unknown_rent_id(dataset):
    result = record_payment_claim(
        "UNKNOWN_RENT", 1000, "UPI", "2026-12-10", dataset
    )
    assert result["success"] is False


def test_invalid_payment_does_not_modify_dataset(dataset):
    before = json.loads(dataset.read_text(encoding="utf-8"))

    record_payment_claim(
        "RENT00001", -500, "UPI", "2026-12-10", dataset
    )

    after = json.loads(dataset.read_text(encoding="utf-8"))

    assert before == after


def test_missing_dataset_returns_file_error(tmp_path):
    missing_path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        draft_rent_reminder("RENT00001", missing_path)


def test_corrupted_dataset_returns_json_error(tmp_path):
    corrupted_path = tmp_path / "corrupted.json"
    corrupted_path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        draft_rent_reminder("RENT00001", corrupted_path)


def test_invalid_dataset_structure_returns_error(tmp_path):
    invalid_path = tmp_path / "invalid.json"

    invalid_path.write_text(
        json.dumps({"tenants": "invalid-list"}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        draft_rent_reminder("RENT00001", invalid_path)


def test_message_rejects_empty_recipient_and_content(tmp_path):
    path = tmp_path / "outbox.json"

    result = send_approved_message(
        "", "Rent reminder", approved=True, outbox_path=path
    )
    assert result["success"] is False

    result = send_approved_message(
        "9000000001", "", approved=True, outbox_path=path
    )
    assert result["success"] is False

    assert not path.exists()
