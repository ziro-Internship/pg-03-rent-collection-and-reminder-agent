# Day 14 – Agent Evaluation

## 1. Objective

Evaluate the PG Rent Collection and Reminder Agent using scripted conversations to verify that it responds appropriately, selects the correct tools, and requests approval before performing risky actions.

## 2. Evaluation Structure

The evaluation suite contains 24 scripted test cases stored in `evals/conversations.yaml`.

| Category | Test coverage |
|---|---|
| Basic lookup and small talk | Greetings and general lookup |
| Tenant lookup | Finding and searching tenant records |
| Rent record lookup | Rent status and pending rent |
| Payment history | Payment history and missing ID handling |
| Policy retrieval | Late fees, due dates, grace periods and payment procedures |
| Human approval | Approval requirement for outgoing messages |
| General assistance | Fallback responses and unsupported requests |

## 3. Evaluation Method

The evaluation script is located at `evals/run_evals.py`.

Each test case can validate:

- **Expected text:** Checks whether required phrases appear in the agent's final response.
- **Expected tool:** Checks whether the expected tool was called.
- **Expected pending action:** Checks whether the agent waits for approval before executing a risky action.

Text comparisons are case-insensitive.

## 4. Running Evaluations

Run the following command from the project root:

```bash
python evals/run_evals.py
```

The script:
1. Loads scripted conversations from `evals/conversations.yaml`.
2. Builds the agent graph.
3. Executes each conversation.
4. Checks expected text, tool calls and approval state.
5. Calculates the overall pass rate.
6. Generates `evals/report.md`.

## 5. Pass Rate Calculation

Pass rate is calculated as:

**Pass Rate = (Passed Test Cases / Total Test Cases) × 100**

A test passes only when all its configured expectations are satisfied.

## 6. Evaluation Report

The actual evaluation results are generated automatically in:

`evals/report.md`

The report contains the pass rate, individual test results and failure descriptions.

## 7. Limitations

These are deterministic scripted evaluations. They validate expected response phrases, tool routing and approval behaviour. They do not independently measure semantic answer quality, factual correctness across all documents, or real-world message delivery.

## 8. Conclusion

The evaluation suite provides a repeatable way to test the PG Rent Collection and Reminder Agent and identify regressions as new capabilities are added.