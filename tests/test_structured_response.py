
import pytest

from pydantic import ValidationError
from langchain_core.messages import HumanMessage

from app.graph import build_graph
from app.llm import OfflineLLM
from app.response_schema import AgentResponse


def run_agent(thread_id, message):
    graph = build_graph(OfflineLLM())

    return graph.invoke(
        {"messages": [HumanMessage(content=message)]},
        {"configurable": {"thread_id": thread_id}},
    )


def test_structured_response_schema():
    response = AgentResponse(
        status="success",
        message="Tenant information retrieved.",
        tool_used="lookup_tenant",
        requires_approval=False,
    )

    assert response.status == "success"
    assert response.tool_used == "lookup_tenant"


def test_invalid_response_status_is_rejected():
    with pytest.raises(ValidationError):
        AgentResponse(
            status="invalid_status",
            message="Invalid response",
        )


def test_plain_question_has_structured_response():
    out = run_agent(
        "structured-plain",
        "Hello",
    )

    response = AgentResponse.model_validate(out["response"])

    assert response.status in {
        "success",
        "needs_clarification",
    }
    assert response.message


def test_risky_action_returns_approval_status():
    out = run_agent(
        "structured-approval",
        "send Ravi: your rent reminder is ready",
    )

    response = AgentResponse.model_validate(out["response"])

    assert response.status == "awaiting_approval"
    assert response.requires_approval is True
    assert response.tool_used == "send_message"
    assert out["pending_action"] is not None


def test_lookup_returns_structured_response():
    out = run_agent(
        "structured-lookup",
        "find Hyderabad",
    )

    response = AgentResponse.model_validate(out["response"])

    assert response.status in {"success", "not_found"}
    assert response.message
