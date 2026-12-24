
"""The agent's state: everything the graph remembers."""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]

    pending_action: dict[str, Any] | None

    approved: bool

    # Pydantic-validated response serialized as a dictionary.
    response: dict[str, Any]
