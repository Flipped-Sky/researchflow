"""Request and response models for the ResearchFlow HTTP API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    user_id: str = "local"
    session_id: str = "web-default"


class ChatResponse(BaseModel):
    answer: str
    active_task_id: str | None = None
    stop_reason: str


class UserScopedRequest(BaseModel):
    user_id: str = "local"
    session_id: str = "web-default"


class MemorySearchRequest(BaseModel):
    query: str
    user_id: str = "local"
    limit: int = Field(default=5, ge=1, le=20)


class MemoryGetRequest(BaseModel):
    source_path: str
    from_line: int = Field(ge=1)
    lines: int = Field(default=40, ge=1, le=200)
    user_id: str = "local"
