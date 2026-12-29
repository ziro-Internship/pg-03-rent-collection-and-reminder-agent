
"""HTTP API for the PG-03 Rent Collection Agent."""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.graph import build_graph, make_response
from app.logger import logger
from langfuse import get_client
from langfuse.langchain import CallbackHandler

load_dotenv()

def get_langfuse_config(config: dict) -> dict:
    """Attach Langfuse tracing to a graph invocation."""
    if not os.getenv("LANGFUSE_PUBLIC_KEY") or not os.getenv("LANGFUSE_SECRET_KEY"):
        return config

    handler = CallbackHandler()

    return {
        **config,
        "callbacks": [handler],
        "metadata": {
            **config.get("metadata", {}),
            "langfuse_session_id": config["configurable"]["thread_id"],
        },
    }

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
    logger.info("Health check requested")
    return {"ok": True}


@app.post("/chat")
def chat(body: ChatIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id,
        }
    }

    logger.info("Chat request received | thread_id=%s", body.thread_id)

    try:
        trace_config = get_langfuse_config(config)

        out = graph.invoke(
        {
            "messages": [
             HumanMessage(content=body.message)
            ]
        },
    trace_config,
)

        logger.info("Chat request completed | thread_id=%s", body.thread_id)

        return {
            "reply": out["messages"][-1].content,
            "pending_action": out.get("pending_action"),
            "response": out.get("response"),
        }

    except Exception:
        logger.exception(
            "Chat request failed | thread_id=%s",
            body.thread_id,
        )
        raise HTTPException(
            status_code=500,
            detail="The agent encountered an unexpected error. Please try again.",
        )


@app.post("/approve")
def approve(body: ApproveIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id,
        }
    }

    logger.info(
        "Approval request received | thread_id=%s | action_id=%s",
        body.thread_id,
        body.action_id,
    )

    try:
        # Read the actual pending action from checkpointed state.
        current = graph.get_state(config)
        pending = current.values.get("pending_action")

        if not pending:
            logger.warning(
                "Approval rejected: no pending action | thread_id=%s",
                body.thread_id,
            )
            raise HTTPException(
                status_code=409,
                detail="There is no pending action to approve or reject.",
            )

        # Prevent approval or rejection of a different action.
        if pending.get("id") != body.action_id:
            logger.warning(
                "Approval rejected: action ID mismatch | thread_id=%s",
                body.thread_id,
            )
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

            logger.info(
                "Action rejected by user | thread_id=%s",
                body.thread_id,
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

        trace_config = get_langfuse_config(config)
        out = graph.invoke(None, trace_config)

        logger.info(
            "Approved action processed | thread_id=%s",
            body.thread_id,
        )

        return {
            "reply": out["messages"][-1].content,
            "pending_action": out.get("pending_action"),
            "response": out.get("response"),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Approval processing failed | thread_id=%s",
            body.thread_id,
        )
        raise HTTPException(
            status_code=500,
            detail="The approval operation failed unexpectedly. Please try again.",
        )


# Serve the Web Chat frontend.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="web-chat",
)
