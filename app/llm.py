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

        # Process the result returned by a tool.
        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is what I found: {last.content}"
            )

        if not isinstance(last, HumanMessage):
            return AIMessage(content="Please provide a request.")

        text = str(last.content).strip()
        lower = text.lower()

        # --------------------------------------------------
        # 1. BASIC CONVERSATION MEMORY
        # --------------------------------------------------

        if any(phrase in lower for phrase in [
            "what is my name",
            "what's my name",
            "do you remember my name",
        ]):
            for message in reversed(messages[:-1]):
                if isinstance(message, HumanMessage):
                    match = re.search(
                        r"\bmy name is ([A-Za-z][A-Za-z ]*)",
                        str(message.content),
                        re.I,
                    )

                    if match:
                        name = match.group(1).strip().rstrip(" .!?")
                        return AIMessage(
                            content=f"Your name is {name}."
                        )

            return AIMessage(
                content="I don't know your name yet. Please tell me your name."
            )

        # --------------------------------------------------
        # 2. DOCUMENT KNOWLEDGE RETRIEVAL
        # --------------------------------------------------

        knowledge_keywords = [
            "rent policy",
            "late payment",
            "late fee",
            "grace period",
            "payment policy",
            "payment procedure",
            "payment verification",
            "verified payment",
            "payment receipt",
            "tenant faq",
            "rental agreement",
            "property procedure",
            "how can i pay",
            "how do i pay",
            "how can i check my rent",
            "what happens if i pay late",
        ]

        if any(keyword in lower for keyword in knowledge_keywords):
            if "retrieve_knowledge" in self.available_tools:
                return self._call(
                    "retrieve_knowledge",
                    {"query": text},
                )

        # --------------------------------------------------
        # 3. ORIGINAL DEMONSTRATION: RECORD LOOKUP
        # --------------------------------------------------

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

        # --------------------------------------------------
        # 4. ORIGINAL DEMONSTRATION: SEND MESSAGE
        # --------------------------------------------------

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

        # --------------------------------------------------
        # 5. TENANT LOOKUP
        # --------------------------------------------------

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

        # --------------------------------------------------
        # 6. RENT RECORD SEARCH
        # --------------------------------------------------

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

        # --------------------------------------------------
        # 7. PAYMENT HISTORY
        # --------------------------------------------------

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
                "retrieve payment history, and search rent policy documents. "
                "Please provide more details about your request."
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