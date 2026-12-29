# PG Rent Collection Agent – Evaluation Report v2

**Day:** 15  
**Date:** 29 December 2026

## 1. Overview

The PG Rent Collection and Reminder Agent was evaluated using scripted conversations and automated unit tests.

Day 15 introduced Langfuse tracing to improve observability of the LangGraph workflow, including agent execution, approval handling and tool calls.

## 2. Evaluation Results

### Automated Test Suite

| Metric | Result |
|---|---:|
| Total tests | 67 |
| Passed | 67 |
| Failed | 0 |
| Pass rate | 100% |
| Execution time | 3.22 seconds |

### Scripted Conversation Evaluations

| Metric | Result |
|---|---:|
| Total conversations | 24 |
| Passed | 24 |
| Failed | 0 |
| Pass rate | 100% |

Evaluation categories include:

- Greetings and small talk
- Tenant lookup
- Rent record lookup
- Payment history
- Rent and payment policy retrieval
- Human approval for risky actions
- General assistance and fallback handling

## 3. Langfuse Tracing Integration

Langfuse was integrated with the LangGraph application using the Langfuse Python SDK and LangChain callback handler.

### Traced workflow

The tracing dashboard captures:

- Root LangGraph execution
- Agent node execution
- Conditional routing after agent execution
- Approval node execution
- Routing after approval
- Tool calls and their arguments

### Trace verification

A live trace was successfully received in the Langfuse dashboard.

The tested reminder request was:

`Send Ravi: Your rent reminder is ready`

The trace showed the agent workflow, approval checks and `send_message` tool call.

Tracing confirms tool execution activity; it does not independently confirm external message delivery.

## 4. Observability Benefits

Langfuse provides visibility into:

1. Agent execution flow.
2. Tool selection and invocation.
3. Workflow execution duration.
4. Inputs and outputs of traced operations.
5. Potential execution errors and bottlenecks.

This makes debugging and monitoring easier as the application grows.

## 5. Failure Analysis

The 24 scripted evaluation cases passed.

No failures were reported by the current evaluation suite. Therefore, no evaluation-specific behavioural fixes were required during this verification run.

## 6. Running Evaluations

Run the automated test suite:

```bash
python -m pytest -q
```

Run scripted agent evaluations:

```bash
python evals/run_evals.py
```

The evaluation runner generates:

`evals/report.md`

## 7. Known Limitations

- Scripted evaluations check configured text, tool calls and approval states; they do not independently establish complete semantic correctness.
- Langfuse tracing depends on valid API credentials and network connectivity.
- Trace visibility does not guarantee external message delivery.
- Real-world SMS and payment gateway integrations are outside the current demo implementation.
- Sensitive tenant information should not be used in tracing demonstrations.

## 8. Conclusion

The agent successfully passed all 67 automated tests and all 24 scripted conversation evaluations.

Langfuse tracing was integrated and verified through the dashboard, providing visibility into the internal LangGraph execution and approval workflow.

**Final evaluation pass rate: 100% (24/24).**