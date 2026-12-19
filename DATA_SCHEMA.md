# Synthetic Data Schema – PG-03 Rent Collection & Reminder Agent

## 1. Overview

The Rent Collection & Reminder Agent uses synthetic data to represent the daily operations of a Paying Guest (PG) or hostel rental business.

The dataset contains information about tenants, properties, monthly rent records, and payments.

The purpose of this schema is to help the agent:
- Identify tenants and their rental details.
- Track monthly rent payments.
- Identify pending and overdue payments.
- Calculate late fees.
- Prepare rent payment reminders.
- Generate rent collection reports.

All data used in the initial project is synthetic and does not represent real tenants or financial transactions.

## 2. Database Tables

The initial system contains four main tables:

1. `tenants`
2. `properties`
3. `rent_records`
4. `payments`

### Table 1: tenants

Stores information about tenants registered in the PG or hostel.

| Field | Data Type | Description |
|---|---|---|
| tenant_id | VARCHAR(20) | Primary key |
| name | VARCHAR(100) | Tenant full name |
| phone | VARCHAR(15) | Contact number |
| email | VARCHAR(100) | Email address |
| city | VARCHAR(50) | Tenant's city |
| property_id | VARCHAR(20) | Foreign key referencing properties |

Sample rows:

| tenant_id | name | phone | email | city | property_id |
|---|---|---|---|---|---|
| TEN001 | Rahul Sharma | 9876543210 | rahul@example.com | Hyderabad | PG001 |
| TEN002 | Priya Reddy | 9876543211 | priya@example.com | Hyderabad | PG002 |
| TEN003 | Arjun Kumar | 9876543212 | arjun@example.com | Vijayawada | PG001 |

### Table 2: properties

Stores PG and hostel property information.

| Field | Data Type | Description |
|---|---|---|
| property_id | VARCHAR(20) | Primary key |
| address | VARCHAR(200) | Property address |
| city | VARCHAR(50) | Property city |
| unit_number | VARCHAR(20) | Room or unit number |

Sample rows:

| property_id | address | city | unit_number |
|---|---|---|---|
| PG001 | Madhapur Main Road | Hyderabad | Room 101 |
| PG002 | Kukatpally Housing Board | Hyderabad | Room 202 |
| PG003 | Benz Circle | Vijayawada | Room 105 |

### Table 3: rent_records

Stores monthly rent details and payment status for each tenant.

| Field | Data Type | Description |
|---|---|---|
| rent_id | VARCHAR(20) | Primary key |
| tenant_id | VARCHAR(20) | Foreign key referencing tenants |
| property_id | VARCHAR(20) | Foreign key referencing properties |
| billing_month | VARCHAR(7) | Billing month in YYYY-MM format |
| monthly_rent_inr | DECIMAL(10,2) | Monthly rent amount |
| due_date | DATE | Rent payment due date |
| payment_status | VARCHAR(20) | Current recorded payment status |

Sample rows:

| rent_id | tenant_id | property_id | billing_month | monthly_rent_inr | due_date | payment_status |
|---|---|---|---|---:|---|---|
| RENT001 | TEN001 | PG001 | 2026-12 | 8000.00 | 2026-12-05 | paid |
| RENT002 | TEN002 | PG002 | 2026-12 | 7500.00 | 2026-12-05 | unpaid |
| RENT003 | TEN003 | PG001 | 2026-12 | 8500.00 | 2026-12-10 | pending |

### Table 4: payments

Stores payment transaction records associated with monthly rent.

| Field | Data Type | Description |
|---|---|---|
| payment_id | VARCHAR(20) | Primary key |
| rent_id | VARCHAR(20) | Foreign key referencing rent_records |
| amount_paid_inr | DECIMAL(10,2) | Amount paid |
| payment_date | DATE | Date of payment |
| payment_method | VARCHAR(30) | Payment method |
| verification_status | VARCHAR(20) | Payment verification status |

Sample rows:

| payment_id | rent_id | amount_paid_inr | payment_date | payment_method | verification_status |
|---|---|---:|---|---|---|
| PAY001 | RENT001 | 8000.00 | 2026-12-03 | UPI | verified |
| PAY002 | RENT003 | 4000.00 | 2026-12-08 | Bank Transfer | pending |

## 3. Relationships Between Tables

The database follows these relationships:

- One property can have multiple tenants.
- One tenant can have multiple monthly rent records.
- One property can have multiple rent records.
- One rent record can have multiple payment records.
- Every payment record must reference an existing rent record.

### Relationship Diagram

```text
PROPERTIES
    |
    | 1 : Many
    |
 TENANTS
    |
    | 1 : Many
    |
RENT_RECORDS
    |
    | 1 : Many
    |
 PAYMENTS
```

## 4. Data Types and Validation Rules

| Field | Validation Rule |
|---|---|
| tenant_id | Must be unique and not null |
| property_id | Must be unique and not null |
| rent_id | Must be unique and not null |
| payment_id | Must be unique and not null |
| phone | Must contain a valid contact number |
| monthly_rent_inr | Must be greater than zero |
| amount_paid_inr | Must be greater than zero |
| billing_month | Must follow YYYY-MM format |
| due_date | Must contain a valid date |
| payment_status | paid, pending, unpaid, or partial |
| verification_status | verified, pending, or rejected |

## 5. Synthetic Data Generation

The project uses Python and the Faker library to generate realistic-looking synthetic records.

The generated dataset should include:

- 50 or more synthetic tenants.
- Multiple PG properties and room numbers.
- Monthly rent records for different tenants.
- Payment records with different payment methods.
- A mixture of paid, pending, unpaid, and partial payments.

The synthetic dataset is generated using:

```bash
python scripts/generate_data.py
```

The initial generic sample dataset is stored in:

```text
data/sample.json
```

Rent-specific synthetic records can be stored separately in:

```text
data/rent_demo.json
```

## 6. Data Security and Privacy

- No real tenant personal information should be included.
- Phone numbers and email addresses must be synthetic.
- Payment records are demonstration data only.
- No real payment transactions are processed by the initial agent.
- Access to tenant information should be restricted to authorized users.
- The agent must not expose one tenant's private information to another tenant.

## 7. How the Agent Uses This Data

| Agent Feature | Tables Used |
|---|---|
| Tenant lookup | tenants, properties |
| Rent status checking | tenants, rent_records |
| Overdue rent identification | rent_records, payments |
| Late-fee calculation | rent_records |
| Payment verification | payments |
| Reminder preparation | tenants, rent_records |
| Collection reports | rent_records, payments |

## 8. Important Business Rules

1. Payment status must be based on recorded and verified payment information.
2. A pending payment must not automatically be treated as a verified payment.
3. Late fees must use a configured fee rate and grace period.
4. The agent must not invent missing payment information.
5. Reminder messages must be prepared for review before external delivery.
6. The agent must distinguish between a reminder being drafted and actually being sent.

## 9. Future Improvements

The schema can be extended with additional tables:

- `reminders` – stores reminder history and delivery status.
- `users` – stores landlord, property manager, and staff accounts.
- `fee_policies` – stores configurable late-fee rules.
- `audit_logs` – tracks important agent activities.

These tables can be introduced when the project moves toward persistent database storage and production deployment.