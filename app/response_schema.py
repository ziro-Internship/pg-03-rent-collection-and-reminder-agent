
"""Validated response schema for the PG-03 agent."""

from typing import Literal

from pydantic import BaseModel, Field


class AgentResponse(BaseModel):
    status: Literal[
        "success",
        "needs_clarification",
        "awaiting_approval",
        "not_found",
        "error",
    ]

    message: str = Field(
        min_length=1,
        description="Clear response shown to the user",
    )

    tool_used: str | None = Field(
        default=None,
        description="Name of the tool used, if applicable",
    )

    requires_approval: bool = False
