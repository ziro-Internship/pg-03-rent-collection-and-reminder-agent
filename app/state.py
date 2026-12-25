
"""Shared state for the PG-03 LangGraph agent."""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):

    # Conversation history
    messages: Annotated[list[BaseMessage], add_messages]

    # Risky operation waiting for approval
    pending_action: dict[str, Any] | None

    # Human approval status
    approved: bool

    # Structured response
    response: dict[str, Any]
