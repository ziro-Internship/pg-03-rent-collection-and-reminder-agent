"""Shared state for the PG-03 LangGraph agent."""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):

    # Conversation history
    messages: Annotated[list[BaseMessage], add_messages]

    # Exact tool call waiting for human approval
    pending_action: dict[str, Any] | None

    # ID of the specific action approved by the user
    approved_action_id: str | None

    # Structured response
    response: dict[str, Any]