
"""PG-03 Rent Collection Agent graph.

Workflow:
START -> agent -> approval -> tools -> agent -> END

Human approval is required before executing sensitive operations.
Each approval is tied to one specific tool-call ID.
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


# --------------------------------------------------
# 1. Load system prompt
# --------------------------------------------------

SYSTEM_PROMPT = (
    Path(__file__).parent / "prompts" / "system.md"
).read_text(encoding="utf-8")


# --------------------------------------------------
# 2. Structured response helper
# --------------------------------------------------

def make_response(
    status: str,
    message: str,
    tool_used: str | None = None,
    requires_approval: bool = False,
) -> dict[str, Any]:

    response = AgentResponse(
        status=status,
        message=message,
        tool_used=tool_used,
        requires_approval=requires_approval,
    )

    return response.model_dump()


# --------------------------------------------------
# 3. Get latest tool result
# --------------------------------------------------

def get_tool_result(messages):
    """Return the latest tool result after the latest user message."""

    for message in reversed(messages):

        if isinstance(message, ToolMessage):
            return message

        if isinstance(message, HumanMessage):
            break

    return None


# --------------------------------------------------
# 4. Classify tool result
# --------------------------------------------------

def classify_tool_result(tool_message):
    """Classify tool output without asking the LLM to decide success."""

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


# --------------------------------------------------
# 5. Build LangGraph workflow
# --------------------------------------------------

def build_graph(llm=None, checkpointer=None):

    # Initialize LLM and register tools.
    model = (llm or get_llm()).bind_tools(TOOLS)

    # ----------------------------------------------
    # Agent node
    # ----------------------------------------------

    def agent(state: AgentState):

        reply = model.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                *state["messages"],
            ]
        )

        # Allow only one tool call per approval cycle.
        # This prevents one approval from authorizing
        # multiple independent operations.
        if len(reply.tool_calls) > 1:

            reply = AIMessage(
                content="Please request one operation at a time."
            )

        # If the LLM requests a tool.
        if reply.tool_calls:

            tool_name = reply.tool_calls[0]["name"]

            response = make_response(
                status="success",
                message=f"Executing requested tool: {tool_name}",
                tool_used=tool_name,
            )

        else:

            # Check the previous tool result.
            previous_tool = get_tool_result(
                state["messages"]
            )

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
                    message=(
                        message
                        or "No matching record was found."
                    ),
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

    # ----------------------------------------------
    # Decide whether approval node is required
    # ----------------------------------------------

    def after_agent(state: AgentState):

        last_message = state["messages"][-1]

        if (
            isinstance(last_message, AIMessage)
            and last_message.tool_calls
        ):
            return "approval"

        return END

    # ----------------------------------------------
    # Approval node
    # ----------------------------------------------

    def approval(state: AgentState):

        calls = state["messages"][-1].tool_calls

        risky = [
            call
            for call in calls
            if call["name"] in NEEDS_APPROVAL
        ]

        # No sensitive operation requested.
        if not risky:

            return {
                "pending_action": None,
                "approved_action_id": None,
            }

        action = risky[0]
        action_id = action["id"]

        # Execute only if this exact action was approved.
        if state.get("approved_action_id") == action_id:

            return {
                "pending_action": None,
                "approved_action_id": None,
            }

        # Otherwise pause and request human approval.
        return {
            "pending_action": action,
            "approved_action_id": None,
            "response": make_response(
                status="awaiting_approval",
                message=(
                    f"Human approval is required before "
                    f"executing {action['name']}."
                ),
                tool_used=action["name"],
                requires_approval=True,
            ),
        }

    # ----------------------------------------------
    # Route after approval node
    # ----------------------------------------------

    def after_approval(state: AgentState):

        if state.get("pending_action"):
            return END

        return "tools"

    # ----------------------------------------------
    # Create graph
    # ----------------------------------------------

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

    # Compile with conversation memory.
    return graph_builder.compile(
        checkpointer=checkpointer or MemorySaver()
    )


# --------------------------------------------------
# 6. CLI testing
# --------------------------------------------------

if __name__ == "__main__":

    graph = build_graph()

    print("\nPG-03 Rent Collection Agent")
    print("Type 'exit' to quit.\n")

    thread_id = "cli-session"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    while True:

        user_input = input("You: ").strip()

        if user_input.lower() in {"exit", "quit"}:
            break

        if not user_input:
            continue

        out = graph.invoke(
            {
                "messages": [
                    HumanMessage(content=user_input)
                ]
            },
            config,
        )

        # Human approval handling.
        if out.get("pending_action"):

            action = out["pending_action"]

            print("\nApproval required:")
            print("Tool:", action["name"])
            print("Arguments:", action["args"])

            choice = input(
                "Approve this action? (yes/no): "
            ).strip().lower()

            if choice == "yes":

                graph.update_state(
                    config,
                    {
                        "approved_action_id": action["id"]
                    },
                    as_node="agent",
                )

                out = graph.invoke(None, config)

            else:

                cancelled_response = make_response(
                    status="success",
                    message="Action cancelled by the user.",
                    tool_used=action["name"],
                )

                graph.update_state(
                    config,
                    {
                        "pending_action": None,
                        "approved_action_id": None,
                        "response": cancelled_response,
                    },
                )

                print("\nAgent: Action cancelled.")
                continue

        print("\nAgent:", out["messages"][-1].content)

        print("Structured response:", out.get("response"))
        print("-" * 50)
