"""FastAPI entry point for the ShopAgent backend."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage

from app.agent.graph import graph
from app.database.connection import init_db
from app.schemas import ApprovalRequest, ChatRequest, ChatResponse
from langgraph.types import Command


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create database tables before accepting API requests."""

    init_db()
    yield


app = FastAPI(title="ShopAgent API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def graph_config(thread_id: str) -> dict[str, dict[str, str]]:
    """Build the config that connects requests to LangGraph memory."""

    return {"configurable": {"thread_id": thread_id}}


def response_from_result(thread_id: str, result: dict[str, Any]) -> ChatResponse:
    """Convert a LangGraph result, including an interrupt, into JSON."""

    interrupts = result.get("__interrupt__", [])
    if interrupts:
        return ChatResponse(
            thread_id=thread_id,
            approval_required=True,
            approval=interrupts[0].value,
        )

    messages = result.get("messages", [])
    message = messages[-1].content if messages else None
    return ChatResponse(thread_id=thread_id, message=message)


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """Send a message to the existing ShopAgent graph."""

    result = graph.invoke(
        {"messages": [HumanMessage(content=request.message)]},
        config=graph_config(request.thread_id),
    )
    return response_from_result(request.thread_id, result)


@app.post("/api/chat/approve", response_model=ChatResponse)
def approve(request: ApprovalRequest) -> ChatResponse:
    """Resume a paused graph after a human approval decision."""

    result = graph.invoke(
        Command(resume="approved" if request.approved else "rejected"),
        config=graph_config(request.thread_id),
    )
    return response_from_result(request.thread_id, result)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
