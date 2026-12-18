"""Strict public request/response contracts."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=4000)
    thread_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    request_id: UUID

    @field_validator("message")
    @classmethod
    def require_message_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A message is required")
        return value


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    thread_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    approval_id: UUID
    approved: StrictBool


class ChatResponse(BaseModel):
    thread_id: str
    message: str | None = None
    approval_required: bool = False
    approval: dict[str, Any] | None = None
