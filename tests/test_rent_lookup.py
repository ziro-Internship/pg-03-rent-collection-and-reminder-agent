import json
import pytest

from app.tools.rent_lookup import lookup_tenant, search_rent_records


@pytest.fixture
def dataset(tmp_path):
    data = {
        "properties": [{"property_id": "PG001", "property_name": "Lakeview PG",
                        "address": "12 Kukatpally Main Road", "area": "Kukatpally",
                        "city": "Hyderabad"}],
        "tenants": [
            {"tenant_id": "TEN0001", "name": "Ananya Reddy", "phone": "+91-9000000001",
             "email": "ananya@example.test", "city": "Hyderabad", "property_id": "PG001",
             "room_number": "A-101"},
            {"tenant_id": "TEN0002", "name": "Rahul Kumar", "phone": "+91-9000000002",
             "email": "rahul@example.test", "city": "Hyderabad", "property_id": "PG001",
             "room_number": "B-202"}
        ],
        "rent_records": [
            {"rent_id": "RENT00001", "tenant_id": "TEN0001", "property_id": "PG001",
             "billing_month": "2026-12", "monthly_rent_inr": 8000, "due_date": "2026-12-05",
             "payment_status": "paid"},
            {"rent_id": "RENT00002", "tenant_id": "TEN0002", "property_id": "PG001",
             "billing_month": "2026-12", "monthly_rent_inr": 7500, "due_date": "2026-12-05",
             "payment_status": "unpaid"},
            {"rent_id": "RENT00003", "tenant_id": "TEN0002", "property_id": "PG001",
             "billing_month": "2026-11", "monthly_rent_inr": 7500, "due_date": "2026-11-05",
             "payment_status": "pending"}
        ],
        "payments": []
    }
    path = tmp_path / "rent_demo.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_lookup_tenant_by_name_and_property(dataset):
    result = lookup_tenant("ananya", dataset)
    assert result["count"] == 1
    assert result["tenants"][0]["tenant_id"] == "TEN0001"
    assert result["tenants"][0]["property"]["area"] == "Kukatpally"


def test_lookup_tenant_by_id(dataset):
    result = lookup_tenant("TEN0002", dataset)
    assert result["tenants"][0]["name"] == "Rahul Kumar"


def test_lookup_empty_query(dataset):
    assert lookup_tenant(" ", dataset)["success"] is False


def test_lookup_no_match(dataset):
    assert lookup_tenant("unknown", dataset)["count"] == 0


def test_search_by_tenant_name(dataset):
    result = search_rent_records("rahul", data_path=dataset)
    assert result["count"] == 2


def test_search_by_month_and_status(dataset):
    result = search_rent_records(billing_month="2026-12",
                                 payment_status="unpaid", data_path=dataset)
    assert result["count"] == 1
    assert result["rent_records"][0]["rent_id"] == "RENT00002"


def test_search_by_locality(dataset):
    assert search_rent_records("Kukatpally", data_path=dataset)["count"] == 3


def test_invalid_status(dataset):
    assert search_rent_records(payment_status="late", data_path=dataset)["success"] is False


def test_invalid_month(dataset):
    assert search_rent_records(billing_month="Dec-2026", data_path=dataset)["success"] is False
