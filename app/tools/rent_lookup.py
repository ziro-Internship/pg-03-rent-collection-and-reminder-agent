"""Read-only tenant and rent search tools for the PG-03 agent."""
import json
from pathlib import Path

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "rent_demo.json"


def _load(data_path=None):
    path = Path(data_path) if data_path else DEFAULT_DATA_PATH
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    for key in ("tenants", "properties", "rent_records", "payments"):
        if not isinstance(data.get(key, []), list):
            raise ValueError(f"'{key}' must be a list")
    return data


def _norm(value):
    return str(value or "").strip().casefold()


def lookup_tenant(query, data_path=None):
    """Find tenants by ID, name, phone, email, city, or room number."""
    term = _norm(query)
    if not term:
        return {"success": False, "message": "Enter a tenant search term.", "count": 0, "tenants": []}

    data = _load(data_path)
    properties = {p.get("property_id"): p for p in data["properties"]}
    matches = []
    for tenant in data["tenants"]:
        fields = [tenant.get(k) for k in
                  ("tenant_id", "name", "phone", "email", "city", "room_number")]
        if any(term in _norm(value) for value in fields):
            item = dict(tenant)
            prop = properties.get(tenant.get("property_id"))
            if prop:
                item["property"] = {k: prop.get(k) for k in
                                    ("property_id", "property_name", "area", "city", "address")}
            matches.append(item)
    return {"success": True, "message": f"Found {len(matches)} tenant(s).",
            "count": len(matches), "tenants": matches}


def search_rent_records(query="", billing_month=None, payment_status=None, data_path=None):
    """Search rent records by tenant, rent/property ID, property name, or locality."""
    term, month, status = _norm(query), _norm(billing_month), _norm(payment_status)
    allowed = {"paid", "unpaid", "pending", "partial"}
    if status and status not in allowed:
        return {"success": False, "message": "Invalid payment_status.", "count": 0, "rent_records": []}
    if month and (len(month) != 7 or month[4] != "-"):
        return {"success": False, "message": "billing_month must use YYYY-MM.", "count": 0, "rent_records": []}

    data = _load(data_path)
    tenants = {t.get("tenant_id"): t for t in data["tenants"]}
    properties = {p.get("property_id"): p for p in data["properties"]}
    results = []
    for rent in data["rent_records"]:
        tenant = tenants.get(rent.get("tenant_id"), {})
        prop = properties.get(rent.get("property_id"), {})
        if month and _norm(rent.get("billing_month")) != month:
            continue
        if status and _norm(rent.get("payment_status")) != status:
            continue
        fields = [rent.get(k) for k in ("rent_id", "tenant_id", "property_id")]
        fields += [tenant.get(k) for k in ("name", "phone")]
        fields += [prop.get(k) for k in ("property_name", "area", "city")]
        if term and not any(term in _norm(value) for value in fields):
            continue
        results.append({
            **rent,
            "tenant": {k: tenant.get(k) for k in ("tenant_id", "name", "phone")},
            "property": {k: prop.get(k) for k in ("property_id", "property_name", "area", "city")}
        })
    return {"success": True, "message": f"Found {len(results)} rent record(s).",
            "count": len(results), "rent_records": results}
