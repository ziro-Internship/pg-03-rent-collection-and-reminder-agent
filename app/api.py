"""HTTP API for the PG-03 Rent Collection Agent."""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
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
    action_id: str = Field(min_length=1, max_length=100)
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

    # Read the actual pending action from checkpointed state.
    current = graph.get_state(config)
    pending = current.values.get("pending_action")

    if not pending:
        raise HTTPException(
            status_code=409,
            detail="There is no pending action to approve or reject.",
        )

    # Prevent approval or rejection of a different action.
    if pending.get("id") != body.action_id:
        raise HTTPException(
            status_code=409,
            detail="Action ID does not match the pending action.",
        )

    if not body.approve:
        cancelled_response = make_response(
            status="success",
            message="Action cancelled by the user.",
            tool_used=pending.get("name"),
        )

        graph.update_state(
            config,
            {
                "pending_action": None,
                "approved_action_id": None,
                "response": cancelled_response,
            },
        )

        return {
            "reply": "Okay, I won't execute that action.",
            "pending_action": None,
            "response": cancelled_response,
        }

    # Authorize only this exact tool call.
    graph.update_state(
        config,
        {
            "approved_action_id": body.action_id,
        },
        as_node="agent",
    )

    out = graph.invoke(None, config)

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
        "response": out.get("response"),
    }