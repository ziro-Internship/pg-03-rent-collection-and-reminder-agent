# PG-03 Rent Collection & Reminder Agent — Adoption Kit

## 1. Overview

The PG-03 Rent Collection & Reminder Agent is a configurable rent-management assistant for hostels and paying guest accommodations.

A new client can use the same application with a different client configuration and dataset. The core application code does not need to be modified for a basic client data swap.

## 2. Client onboarding

### Step 1: Configure the client

Edit `config/client.yaml`:

```yaml
client_name: Green Valley Hostel
business_type: hostel
city: Hyderabad
language: en
timezone: Asia/Kolkata
contact_hours: "09:00-21:00"
currency: INR

data_file: client_b.json

needs_approval:
  - send_message
  - send_approved_message
  - record_payment_claim
  - schedule_rent_followup
```

### Step 2: Prepare client data

Place the client's synthetic or appropriately authorized dataset in the `data/` directory.

Configure its filename using `data_file`.

The dataset must follow this JSON structure:

- `metadata`
- `properties`
- `tenants`
- `rent_records`
- `payments`

Required record fields must follow the existing dataset schema. Maintain valid relationships between tenant IDs, property IDs, rent IDs, and payment IDs.

Never commit real tenant personal information to a public repository. Use synthetic data for demonstrations and testing.

### Step 3: Configure environment variables

Configure required model and monitoring credentials in `.env` or the deployment platform's environment settings.

Never commit `.env` or expose API keys.

### Step 4: Start the application

Using Docker Compose:

```bash
docker compose up --build
```

Open the application at:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

Health check:

`http://localhost:8000/health`

## 3. Client configuration fields

| Field | Purpose |
|---|---|
| client_name | Business name |
| business_type | Type of business |
| city | Client's city |
| language | Preferred language |
| timezone | Client timezone |
| contact_hours | Permitted contact hours |
| currency | Business currency |
| data_file | Dataset selected for the client |
| needs_approval | Actions requiring human approval |

## 4. Client swap test

The project includes two synthetic client datasets:

- Client A: `data/rent_demo.json`
- Client B: `data/client_b.json`

To switch clients, change only `data_file` in `config/client.yaml`.

For Client A:

```yaml
client_name: Demo PG Client
data_file: rent_demo.json
```

For Client B:

```yaml
client_name: Green Valley Hostel
data_file: client_b.json
```

The automated swap test is located at:

`tests/test_client_swap.py`

Run it using:

```bash
python -m pytest tests/test_client_swap.py -v
```

The test verifies that:

1. Client A's tenant records are retrieved when Client A is selected.
2. Client B's tenant records are retrieved after changing the configuration.
3. The same LangChain tool is used for both clients.
4. No application-code changes are needed for the dataset switch.

## 5. Safety and approval

The agent uses human approval for configured risky actions, including:

- Sending approved messages.
- Recording payment claims.
- Scheduling rent follow-ups.

Tenant-reported payment claims remain pending until verified. Only verified payments are used for payment statements and receipts.

## 6. Current limitations

This adoption kit demonstrates configuration-based dataset switching. It is not yet a fully isolated multi-tenant production platform.

- Only one client configuration is active per application instance.
- The knowledge-base documents are currently shared.
- Message outbox and follow-up calendar storage are not yet client-isolated.
- Messaging, payments, and calendar operations are local demo implementations, not live external integrations.
- Production onboarding requires authentication, authorization, data protection, durable storage, backups, and client-specific operational isolation.

## 7. Verification results

Day 17 validation:

- Client configuration loader: passed.
- Client B dataset lookup: passed.
- Automated client swap test: 1 passed.
- Complete pytest suite: 68 passed.

