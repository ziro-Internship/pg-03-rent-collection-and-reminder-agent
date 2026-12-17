# Problem & Users

## 1. Problem Overview

Rent collection is a recurring operational task for landlords and property managers. Every month, they need to identify tenants who owe rent, check payment records, follow up on overdue payments, and keep tenants informed about due dates and outstanding balances.

When these activities are handled manually through spreadsheets, phone calls, and messaging apps, the process becomes time-consuming and inconsistent.

The Rent Collection & Reminder Agent aims to simplify this process by organizing rent information, answering collection-related questions, calculating overdue amounts using a configured fee policy, and preparing reminders for review.

## 2. Target Users

### Primary Users

- **Landlords / Property Owners:** Need to monitor rent collection across their properties.
- **Property Managers:** Manage multiple properties, track tenant payments, and follow up on overdue rent.

### Secondary Users

- **Tenants:** Need clear information about rent amounts, due dates, payment status, and outstanding balances.
- **Collection Staff:** Assist with payment-record checks and tenant follow-ups.

## 3. User Pain Points

1. **Scattered Records:** Tenant, property, rent, and payment details may be stored in different spreadsheets or documents.
2. **Manual Status Checking:** Managers spend time checking records to identify paid, pending, and overdue rent.
3. **Late Follow-ups:** Manually remembering due dates and contacting tenants can lead to missed reminders.
4. **Unclear Outstanding Amounts:** Calculating overdue days, late fees, and total amounts manually can cause errors.
5. **Limited Collection Visibility:** Managers may struggle to quickly understand total rent due, collected rent, and outstanding payments.

## 4. User Stories

1. As a property manager, I want to look up a tenant by name, tenant ID, or contact detail so that I can quickly find their rental information.

2. As a property manager, I want to view rent status for a selected billing month so that I can identify paid, pending, and overdue rent records.

3. As a landlord, I want to see a collection summary for my properties so that I can understand how much rent has been collected and how much remains outstanding.

4. As a property manager, I want the agent to calculate overdue days and late fees using a configured fee rate and grace period so that outstanding amounts are calculated consistently.

5. As a property manager, I want the agent to prepare personalized rent reminders so that I can review them before sending them to tenants.

## 5. Expected Outcome

The agent should reduce repetitive rent-collection work by making tenant and rent information easier to retrieve, providing consistent calculations, and preparing reminders for human review.

The agent must not claim that a tenant has paid unless verified payment records confirm it. It must distinguish between a reminder draft and a message that has actually been sent.

## 6. Initial Project Scope

- Tenant information lookup.
- Monthly rent-status tracking.
- Overdue rent identification.
- Late-fee calculation using an explicitly configured policy.
- Rent reminder generation.
- Human approval before sending external reminders.
- No real payment processing unless a trusted payment integration is added later.