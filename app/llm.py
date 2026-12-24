
"""LLM configuration and offline tool-calling fallback."""

import os
import re
import uuid

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)


class OfflineLLM:
    """Rule-based fallback for testing without an API key."""

    def bind_tools(self, tools):
        self.available_tools = {tool.name for tool in tools}
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]

        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is what I found: {last.content}"
            )

        if not isinstance(last, HumanMessage):
            return AIMessage(content="Please provide a request.")

        text = str(last.content).strip()
        lower = text.lower()

        # Original demonstration: record lookup
        found = re.search(
            r"(?:find|look ?up|search)\s+(.+)",
            text,
            re.I,
        )

        if found:
            query = found.group(1).strip(" .?!")

            if "lookup_record" in self.available_tools:
                return self._call(
                    "lookup_record",
                    {"query": query},
                )

        # Original demonstration: send a message
        sent = re.search(
            r"(?:send|message)\s+(\w+)\s*[:,-]\s*(.+)",
            text,
            re.I,
        )

        if sent and "send_message" in self.available_tools:
            return self._call(
                "send_message",
                {
                    "to": sent.group(1),
                    "text": sent.group(2).strip(),
                },
            )

        # Rent-management tenant lookup
        if any(x in lower for x in [
            "find tenant",
            "search tenant",
            "tenant details",
        ]):
            query = re.sub(
                r"^(find tenant|search tenant|tenant details for)\s*",
                "",
                text,
                flags=re.I,
            ).strip()

            return self._call(
                "lookup_tenant",
                {"query": query},
            )

        # Rent-management search
        if any(x in lower for x in [
            "rent status",
            "rent records",
            "pending rent",
        ]):
            rent_id = re.search(
                r"\bRNT-[A-Za-z0-9-]+\b",
                text,
                re.I,
            )

            return self._call(
                "search_rent_records",
                {"query": rent_id.group(0) if rent_id else ""},
            )

        # Payment history
        if "payment history" in lower:
            rent_id = re.search(
                r"\bRNT-[A-Za-z0-9-]+\b",
                text,
                re.I,
            )

            if rent_id:
                return self._call(
                    "get_payment_history",
                    {"rent_id": rent_id.group(0)},
                )

        return AIMessage(
            content=(
                "I can look up records, find tenants, search rent records, "
                "and retrieve payment history. Please provide a search term "
                "or rent ID."
            )
        )

    def _call(self, name, args):
        if name not in getattr(self, "available_tools", set()):
            return AIMessage(
                content=f"The tool {name} is not registered."
            )

        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": name,
                    "args": args,
                    "id": f"call_{uuid.uuid4().hex[:8]}",
                    "type": "tool_call",
                }
            ],
        )


def get_llm():
    model = os.getenv("LLM_MODEL", "").strip()

    if not model:
        return OfflineLLM()

    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0)
