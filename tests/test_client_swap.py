import yaml

import app.client_config as client_config
from app.tools import lookup_tenant


def write_client_config(path, client_name, data_file):
    config = {
        "client_name": client_name,
        "business_type": "hostel",
        "city": "Hyderabad",
        "language": "en",
        "timezone": "Asia/Kolkata",
        "contact_hours": "09:00-21:00",
        "currency": "INR",
        "data_file": data_file,
        "needs_approval": [
            "send_message",
            "send_approved_message",
            "record_payment_claim",
            "schedule_rent_followup",
        ],
    }

    path.write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )


def test_switching_client_config_switches_tenant_data(tmp_path, monkeypatch):
    config_path = tmp_path / "client.yaml"

    # Select Client A
    write_client_config(
        config_path,
        client_name="Demo PG Client",
        data_file="rent_demo.json",
    )
    monkeypatch.setattr(
        client_config,
        "DEFAULT_CONFIG_PATH",
        config_path,
    )

    client_a_result = lookup_tenant.invoke(
        {"query": "TEN0001"}
    )

    assert client_a_result["success"] is True
    assert client_a_result["tenants"][0]["tenant_id"] == "TEN0001"

    # Switch to Client B by changing only the configuration
    write_client_config(
        config_path,
        client_name="Green Valley Hostel",
        data_file="client_b.json",
    )

    client_b_result = lookup_tenant.invoke(
        {"query": "GV-TEN001"}
    )

    assert client_b_result["success"] is True
    assert client_b_result["tenants"][0]["tenant_id"] == "GV-TEN001"
    assert (
        client_b_result["tenants"][0]["property"]["property_name"]
        == "Green Valley Hostel"
    )