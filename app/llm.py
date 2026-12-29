
"""LLM configuration and offline tool-calling fallback."""

import json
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

        # --------------------------------------------------
        # 1. FORMAT TOOL RESULTS
        # --------------------------------------------------

        if isinstance(last, ToolMessage):
            return self._format_tool_result(last)

        if not isinstance(last, HumanMessage):
            return AIMessage(content="Please provide a request.")

        text = str(last.content).strip()
        lower = text.casefold()

        # --------------------------------------------------
        # 2. BASIC GREETINGS
        # --------------------------------------------------

        
        if re.fullmatch(
            r"(hi|hello|hey|good morning|good afternoon|good evening)"
            r"[!. ]*",
            lower,
        ):
            return AIMessage(
                content=(
                    "Hello! Welcome to the PG Rent Assistant. "
                    "I can help you look up tenants and rent records, "
                    "check payment history, and answer questions "
                    "about rent and payment policies. "
                    "How can I help you?"
                )
            )


        # --------------------------------------------------
        # 3. BASIC CONVERSATION MEMORY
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
                content=(
                    "I don't know your name yet. "
                    "Please tell me your name."
                )
            )

        # --------------------------------------------------
        # 4. TENANT LOOKUP
        # IMPORTANT: Keep this before generic record lookup.
        # --------------------------------------------------

        tenant_match = re.match(
            r"^(?:find|search)\s+tenant\s+(.+)$",
            text,
            re.I,
        )

        tenant_details_match = re.match(
            r"^tenant\s+details\s+for\s+(.+)$",
            text,
            re.I,
        )

        if tenant_match or tenant_details_match:

            query = (
                tenant_match.group(1)
                if tenant_match
                else tenant_details_match.group(1)
            ).strip(" .?!")

            return self._call(
                "lookup_tenant",
                {"query": query},
            )

        # Also support requests such as:
        # "Find details of tenant Ravi"
        tenant_of_match = re.match(
            r"^(?:find|search)\s+details\s+of\s+tenant\s+(.+)$",
            text,
            re.I,
        )

        if tenant_of_match:
            return self._call(
                "lookup_tenant",
                {"query": tenant_of_match.group(1).strip()},
            )

        # --------------------------------------------------
        # 5. DOCUMENT KNOWLEDGE RETRIEVAL
        # --------------------------------------------------

        knowledge_keywords = [
            "rent policy",
            "rent due date",
            "late payment",
            "late fee",
            "grace period",
            "payment policy",
            "payment procedure",
            "payment verification",
            "payment verified",
            "payments verified",
            "verified payment",
            "verify payment",
            "verify a payment",
            "how are payments verified",
            "how is payment verified",
            "how do you verify payment",
            "how can payment be verified",
            "payment receipt",
            "tenant faq",
            "rental agreement",
            "property procedure",
            "how can i pay",
            "how do i pay",
            "how can i check my rent",
            "what happens if i pay late",
            "what happens after payment",
            "payment claim",
        ]

        if any(keyword in lower for keyword in knowledge_keywords):
            return self._call(
                "retrieve_knowledge",
                {"query": text},
            )

        # --------------------------------------------------
        # 6. PAYMENT HISTORY
        # --------------------------------------------------

        if "payment history" in lower:
            rent_id = re.search(
                r"\bRENT-[A-Za-z0-9-]+\b|\bRENT\d+\b",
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
                    "Please provide the rent record ID "
                    "to retrieve payment history."
                )
            )

        # --------------------------------------------------
        # 7. RENT RECORD SEARCH
        # --------------------------------------------------

        if any(x in lower for x in [
            "rent status",
            "rent records",
            "pending rent",
            "search rent",
            "find rent",
        ]):
            rent_id = re.search(
                r"\bRENT-[A-Za-z0-9-]+\b|\bRENT\d+\b",
                text,
                re.I,
            )

            return self._call(
                "search_rent_records",
                {
                    "query": rent_id.group(0) if rent_id else text
                },
            )

        # --------------------------------------------------
        # 8. SEND MESSAGE
        # --------------------------------------------------

        sent = re.search(
            r"(?:send|message)\s+(\w+)\s*[:,-]\s*(.+)",
            text,
            re.I,
        )

        if sent:
            return self._call(
                "send_message",
                {
                    "to": sent.group(1),
                    "text": sent.group(2).strip(),
                },
            )

        # --------------------------------------------------
        # 9. ORIGINAL DEMONSTRATION: RECORD LOOKUP
        # --------------------------------------------------

        found = re.search(
            r"(?:find|look ?up|search)\s+(.+)",
            text,
            re.I,
        )

        if found:
            query = found.group(1).strip(" .?!")

            return self._call(
                "lookup_record",
                {"query": query},
            )

        # --------------------------------------------------
        # 10. FALLBACK
        # --------------------------------------------------

        return AIMessage(
            content=(
                "Hello! I can help you with:\n"
                "- Finding tenants\n"
                "- Searching rent records\n"
                "- Checking payment history\n"
                "- Understanding rent policies\n"
                "- Understanding payment verification\n"
                "- Preparing rent reminders\n\n"
                "What would you like to do?"
            )
        )

    # --------------------------------------------------
    # FORMAT TOOL RESULTS
    # --------------------------------------------------

    def _format_tool_result(self, tool_message):

        content = tool_message.content
        # Preserve original demo lookup response format
        if tool_message.name == "lookup_record":
            return AIMessage(
                content=f"Here is what I found:\n{content}"
            )
        if isinstance(content, str):
            try:
                content = json.loads(content)
            except (ValueError, TypeError):
                return AIMessage(content=str(content))

        if not isinstance(content, dict):
            return AIMessage(content=str(content))

        # ----------------------------------------------
        # Tenant lookup result
        # ----------------------------------------------

        if tool_message.name == "lookup_tenant":

            tenants = content.get("tenants", [])

            if not tenants:
                return AIMessage(
                    content=(
                        "I couldn't find a matching tenant in the "
                        "current dataset. Please check the spelling "
                        "or provide the tenant ID."
                    )
                )

            lines = [
                f"Found {len(tenants)} matching tenant(s):"
            ]

            for tenant in tenants:
                lines.extend([
                    "",
                    f"Name: {tenant.get('name', 'N/A')}",
                    f"Tenant ID: {tenant.get('tenant_id', 'N/A')}",
                    f"Phone: {tenant.get('phone', 'N/A')}",
                    f"Email: {tenant.get('email', 'N/A')}",
                    f"Room: {tenant.get('room_number', 'N/A')}",
                ])

                prop = tenant.get("property", {})

                if prop:
                    lines.append(
                        f"Property: {prop.get('property_name', 'N/A')}"
                    )

            return AIMessage(content="\n".join(lines))

        
        # ----------------------------------------------
        # Knowledge retrieval result
        # ----------------------------------------------

        if tool_message.name == "retrieve_knowledge":

            results = content.get("results", [])

            if not results:
                return AIMessage(
                    content=(
                        "I couldn't find relevant information "
                        "in the available policy documents."
                    )
                )

            query = str(content.get("query", "")).casefold()

            # Prefer the document most relevant to the question.
            preferred_source = None

            rent_terms = [
                "late payment",
                "late fee",
                "grace period",
                "rent due",
                "rent policy",
                "rental agreement",
                "due date",
            ]

            payment_terms = [
                "payment verification",
                "verify payment",
                "verified payment",
                "payment receipt",
                "payment claim",
                "payment history",
                "payment method",
                "payment procedure",
                "payment policy",
                "how do i pay",
                "how can i pay",
            ]

            # Rent-specific questions get priority.
            if any(term in query for term in rent_terms):
                preferred_source = "rent_policy.txt"

            elif any(term in query for term in payment_terms):
                preferred_source = "payment_policy.txt"

            elif "rent" in query:
                preferred_source = "rent_policy.txt"

            elif "payment" in query:
                preferred_source = "payment_policy.txt"

            if preferred_source:
                results.sort(
                    key=lambda item: (
                        item.get("source") != preferred_source,
                        -item.get("score", 0),
                    )
                )
            else:
                results.sort(
                    key=lambda item: item.get("score", 0),
                    reverse=True,
                )

            lines = ["Here is what I found in the policy documents:"]

            for item in results[:2]:
                source = item.get("source", "Knowledge base")
                passage = item.get("content", "").strip()

                if passage:
                    lines.extend([
                        "",
                        f"Source: {source}",
                        passage,
                    ])

            lines.extend([
                "",
                "This answer is based on the available "
                "knowledge-base documents."
            ])

            return AIMessage(content="\n".join(lines))

        # Generic tool results
        if content.get("success") is False:
            return AIMessage(
                content=content.get(
                    "message",
                    "The requested operation could not be completed."
                )
            )

        if tool_message.name == "lookup_record":
            return AIMessage(
                content=f"Here is what I found:\n{content}"
            )

        if "message" in content:
            return AIMessage(content=str(content["message"]))

        if "count" in content and content["count"] == 0:
            return AIMessage(content="No matching records were found.")

        return AIMessage(
            content=f"Here is what I found:\n{json.dumps(content, indent=2, ensure_ascii=False)}"
        )

        # Generic tool results
        if content.get("success") is False:
            return AIMessage(
                content=content.get(
                    "message",
                    "The requested operation could not be completed."
                )
            )

        if tool_message.name == "lookup_record":
            return AIMessage(
                content=f"Here is what I found:\n{content}"
            )

        if "message" in content:
            return AIMessage(content=str(content["message"]))

        if "count" in content and content["count"] == 0:
            return AIMessage(content="No matching records were found.")

        return AIMessage(
            content=f"Here is what I found:\n{json.dumps(content, indent=2, ensure_ascii=False)}"
        )
    # --------------------------------------------------
    # TOOL CALL HELPER
    # --------------------------------------------------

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
