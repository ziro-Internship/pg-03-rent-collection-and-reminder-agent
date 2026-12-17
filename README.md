
# PG-03 · Rent Collection & Reminder Agent

An AI-powered agent designed to help PG and hostel owners automate rent collection, payment reminders, late fee calculations, and UPI payment reconciliation.

Built as part of the **Ziro.digital 20-Day Agent Internship**.

## Who uses it

PG and hostel owners or managers who handle tenant rent collection and payment tracking.

## What it does

- Identifies pending and overdue rent payments.
- Prepares rent due reminders.
- Generates payment links.
- Calculates late fees based on configured rules.
- Reconciles UPI payments with tenant records.
- Supports human approval before important actions.

## How it works

The agent receives a request, understands the owner's intent, and selects the appropriate tools.

Read-only operations can execute directly. Actions such as sending reminder batches require human approval before execution.

```text
START
  |
AGENT
  |
TOOL SELECTION
  |
APPROVAL REQUIRED?
  |
HUMAN REVIEW
  |
EXECUTE APPROVED ACTION
  |
AGENT RESPONSE
  |
END
```

## Run it

```bash
python -m venv .venv

# Windows Git Bash
source .venv/Scripts/activate

pip install -r requirements.txt

python scripts/generate_data.py --rows 200
python -m app.graph
```

For the API:

```bash
uvicorn app.api:app --reload
```

## Tests and evals

```bash
pytest -q
python evals/run_evals.py
```

## Deploy

```bash
docker compose up --build
```

## Repo map

| Path | Purpose |
|---|---|
| PROBLEM.md | Business problem and user stories |
| DATA_SCHEMA.md | Data structure |
| DESIGN.md | Agent architecture |
| app/ | Agent implementation |
| app/tools/ | Agent tools |
| tests/ | Unit tests |
| evals/ | Agent evaluation |
| scripts/ | Utility scripts |
| config/ | Configuration |

## Rules

- Never commit API keys or `.env` files.
- Never expose real tenant information.
- Require human approval before sending reminder batches.
- Never fabricate payment or tenant records.
