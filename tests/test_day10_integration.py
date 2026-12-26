from langchain_core.messages import AIMessage, HumanMessage

from app.graph import build_graph
from app.llm import OfflineLLM


def test_agent_automatically_retrieves_rent_policy():
    graph = build_graph(OfflineLLM())

    config = {
        "configurable": {
            "thread_id": "day10-rag-rent"
        }
    }

    result = graph.invoke({
        "messages": [
            HumanMessage(
                content="What is the late payment policy?"
            )
        ]
    }, config)

    assert result["messages"]
    assert isinstance(result["messages"][-1], AIMessage)

    answer = result["messages"][-1].content.lower()

    assert "rental agreement" in answer
    assert "late fee" in answer


def test_agent_retrieves_payment_policy():
    graph = build_graph(OfflineLLM())

    config = {
        "configurable": {
            "thread_id": "day10-rag-payment"
        }
    }

    result = graph.invoke({
        "messages": [
            HumanMessage(
                content="What is the payment verification policy?"
            )
        ]
    }, config)

    answer = result["messages"][-1].content.lower()

    assert "verified" in answer
    assert "payment" in answer
def test_agent_remembers_name_in_same_thread():
    graph = build_graph(OfflineLLM())

    config = {
        "configurable": {
            "thread_id": "day10-memory-test"
        }
    }

    graph.invoke({
        "messages": [
            HumanMessage(content="My name is Ravi")
        ]
    }, config)

    result = graph.invoke({
        "messages": [
            HumanMessage(content="What is my name?")
        ]
    }, config)

    assert "Ravi" in result["messages"][-1].content


def test_memory_is_separate_between_threads():
    graph = build_graph(OfflineLLM())

    thread_one = {
        "configurable": {
            "thread_id": "memory-user-one"
        }
    }

    thread_two = {
        "configurable": {
            "thread_id": "memory-user-two"
        }
    }

    graph.invoke({
        "messages": [
            HumanMessage(content="My name is Ravi")
        ]
    }, thread_one)

    result = graph.invoke({
        "messages": [
            HumanMessage(content="What is my name?")
        ]
    }, thread_two)

    assert "don't know your name" in result["messages"][-1].content.lower()