
from langchain_core.messages import HumanMessage, AIMessage

from app.graph import build_graph
from app.llm import OfflineLLM


def test_graph_runs_end_to_end():
    graph = build_graph(OfflineLLM())

    result = graph.invoke(
        {
            "messages": [
                HumanMessage(content="find Hyderabad")
            ]
        },
        {
            "configurable": {
                "thread_id": "day9-test-1"
            }
        },
    )

    assert result["messages"]
    assert isinstance(result["messages"][-1], AIMessage)
    assert "Here is what I found" in result["messages"][-1].content


def test_graph_handles_normal_question():
    graph = build_graph(OfflineLLM())

    result = graph.invoke(
        {
            "messages": [
                HumanMessage(content="Hello")
            ]
        },
        {
            "configurable": {
                "thread_id": "day9-test-2"
            }
        },
    )

    assert result["messages"]
    assert result["response"]["status"] in {
        "success",
        "needs_clarification",
    }


def test_graph_routes_risky_action_to_approval():
    graph = build_graph(OfflineLLM())

    result = graph.invoke(
        {
            "messages": [
                HumanMessage(
                    content="send Ravi: rent reminder"
                )
            ]
        },
        {
            "configurable": {
                "thread_id": "day9-test-3"
            }
        },
    )

    assert result["pending_action"]["name"] == "send_message"
    assert result["response"]["status"] == "awaiting_approval"
    assert result["response"]["requires_approval"] is True


def test_graph_preserves_conversation_state():
    graph = build_graph(OfflineLLM())

    config = {
        "configurable": {
            "thread_id": "day9-history-test"
        }
    }

    graph.invoke(
        {
            "messages": [
                HumanMessage(content="Hello")
            ]
        },
        config,
    )

    result = graph.get_state(config)

    assert result.values["messages"]
    assert len(result.values["messages"]) >= 2
