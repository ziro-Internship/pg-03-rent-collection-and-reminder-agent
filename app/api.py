
"""HTTP API for the PG-03 Rent Collection Agent."""

from dotenv import load_dotenv
from fastapi import FastAPI
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.graph import build_graph, make_response

load_dotenv()

app = FastAPI(
    title="PG-03 Rent Collection Agent",
    description="AI-powered rent collection and reminder assistant",
)

graph = build_graph()


class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ApproveIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approve: bool


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/chat")
def chat(body: ChatIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id,
        }
    }

    out = graph.invoke(
        {
            "messages": [
                HumanMessage(content=body.message)
            ]
        },
        config,
    )

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
        "response": out.get("response"),
    }


@app.post("/approve")
def approve(body: ApproveIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id,
        }
    }

    if not body.approve:
        graph.update_state(
            config,
            {
                "pending_action": None,
                "response": make_response(
                    status="success",
                    message="Okay, the requested action was cancelled.",
                ),
            },
        )

        return {
            "reply": "Okay, I won't do that.",
            "pending_action": None,
            "response": make_response(
                status="success",
                message="Action cancelled by the user.",
            ),
        }

    graph.update_state(
        config,
        {"approved": True},
        as_node="agent",
    )

    out = graph.invoke(None, config)

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
        "response": out.get("response"),
    }
