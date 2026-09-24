"""Pydantic models used by the frontend API."""

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """A new message in an existing or new conversation thread."""

    message: str = Field(min_length=1)
    thread_id: str = Field(min_length=1)


class ApprovalRequest(BaseModel):
    """A human decision for a paused graph invocation."""

    thread_id: str = Field(min_length=1)
    approved: bool


class ChatResponse(BaseModel):
    """Consistent response envelope for chat and approval requests."""

    thread_id: str
    message: str | None = None
    approval_required: bool = False
    approval: dict[str, Any] | None = None