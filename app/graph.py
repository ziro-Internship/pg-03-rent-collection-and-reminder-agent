
"""PG-03 Rent Collection Agent graph.

START -> agent -> approval -> tools -> agent -> END
"""

import json
from pathlib import Path
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.llm import get_llm
from app.state import AgentState
from app.tools import NEEDS_APPROVAL, TOOLS
from app.response_schema import AgentResponse


SYSTEM_PROMPT = (
    Path(__file__).parent / "prompts" / "system.md"
).read_text(encoding="utf-8")


def make_response(
    status: str,
    message: str,
    tool_used: str | None = None,
    requires_approval: bool = False,
) -> dict[str, Any]:
    """Validate and serialize every structured response."""

    response = AgentResponse(
        status=status,
        message=message,
        tool_used=tool_used,
        requires_approval=requires_approval,
    )

    return response.model_dump()


def get_tool_result(messages):
    """Find the latest tool result from the current user request."""

    for message in reversed(messages):
        if isinstance(message, ToolMessage):
            return message

        # Do not accidentally reuse an earlier conversation's tool result.
        if isinstance(message, HumanMessage):
            break

    return None

def classify_tool_result(tool_message):
    """Determine whether the latest tool operation succeeded."""

    if tool_message is None:
        return "success"

    content = tool_message.content

    if isinstance(content, str):
        try:
            content = json.loads(content)
        except (ValueError, TypeError):
            return "success"

    if isinstance(content, dict):
        if content.get("success") is False:
            return "not_found"

        if content.get("count") == 0:
            return "not_found"

    return "success"


def build_graph(llm=None, checkpointer=None):
    model = (llm or get_llm()).bind_tools(TOOLS)

    def agent(state: AgentState):
        reply = model.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                *state["messages"],
            ]
        )

        if reply.tool_calls:
            tool_name = reply.tool_calls[0]["name"]

            response = make_response(
                status="success",
                message=f"Executing requested tool: {tool_name}",
                tool_used=tool_name,
            )

        else:
            previous_tool = get_tool_result(state["messages"])

            tool_name = (
                previous_tool.name
                if previous_tool is not None
                else None
            )

            status = classify_tool_result(previous_tool)

            message = (
                reply.content
                if isinstance(reply.content, str)
                else str(reply.content)
            )

            if status == "not_found":
                response = make_response(
                    status="not_found",
                    message=message or "No matching record was found.",
                    tool_used=tool_name,
                )

            elif any(
                phrase in message.lower()
                for phrase in [
                    "please provide",
                    "please specify",
                    "i need more information",
                    "could you clarify",
                ]
            ):
                response = make_response(
                    status="needs_clarification",
                    message=message,
                    tool_used=tool_name,
                )

            else:
                response = make_response(
                    status="success",
                    message=message or "Request processed.",
                    tool_used=tool_name,
                )

        return {
            "messages": [reply],
            "response": response,
        }

    def after_agent(state: AgentState):
        last = state["messages"][-1]

        if isinstance(last, AIMessage) and last.tool_calls:
            return "approval"

        return END

    def approval(state: AgentState):
        calls = state["messages"][-1].tool_calls

        risky = [
            call
            for call in calls
            if call["name"] in NEEDS_APPROVAL
        ]

        if risky and not state.get("approved"):
            action = risky[0]

            return {
                "pending_action": action,
                "response": make_response(
                    status="awaiting_approval",
                    message=(
                        f"Human approval is required before executing "
                        f"{action['name']}."
                    ),
                    tool_used=action["name"],
                    requires_approval=True,
                ),
            }

        return {
            "pending_action": None,
            "approved": False,
        }

    def after_approval(state: AgentState):
        return (
            END
            if state.get("pending_action")
            else "tools"
        )

    graph_builder = StateGraph(AgentState)

    graph_builder.add_node("agent", agent)
    graph_builder.add_node("approval", approval)
    graph_builder.add_node("tools", ToolNode(TOOLS))

    graph_builder.add_edge(START, "agent")

    graph_builder.add_conditional_edges(
        "agent",
        after_agent,
        ["approval", END],
    )

    graph_builder.add_conditional_edges(
        "approval",
        after_approval,
        ["tools", END],
    )

    graph_builder.add_edge("tools", "agent")

    return graph_builder.compile(
        checkpointer=checkpointer or MemorySaver()
    )


if __name__ == "__main__":
    from dotenv import load_dotenv
    from langchain_core.messages import HumanMessage

    load_dotenv()

    graph = build_graph()

    config = {
        "configurable": {
            "thread_id": "cli",
        }
    }

    print("PG-03 Rent Collection Agent")
    print("Type 'exit' to stop.")

    while True:
        user_input = input("> ").strip()

        if user_input.lower() == "exit":
            break

        out = graph.invoke(
            {"messages": [HumanMessage(content=user_input)]},
            config,
        )

        if out.get("pending_action"):
            print("Approval required:")
            print(out["pending_action"])

            decision = input("Approve? (y/n): ").strip().lower()

            if decision == "y":
                graph.update_state(
                    config,
                    {"approved": True},
                    as_node="agent",
                )

                out = graph.invoke(None, config)

            else:
                graph.update_state(
                    config,
                    {
                        "pending_action": None,
                        "response": make_response(
                            status="success",
                            message="Action cancelled by the user.",
                        ),
                    },
                )

        print("Reply:", out["messages"][-1].content)
        print("Structured response:", out.get("response"))
