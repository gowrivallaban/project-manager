"""Request/response schemas for the AI assistant endpoints."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ChatConfirm(BaseModel):
    tool_call_id: str
    approved: bool


class ChatRequest(BaseModel):
    # Neutral messages, held and re-sent verbatim by the frontend.
    messages: list[dict[str, Any]] = Field(default_factory=list)
    project_id: Optional[int] = None
    confirm: Optional[ChatConfirm] = None


class DraftEmailRequest(BaseModel):
    context: str = Field(..., description="Page/item context, e.g. 'Risk: DB migration slipping'.")
    to_name: Optional[str] = None
    subject_hint: Optional[str] = None


class DraftEmailResponse(BaseModel):
    subject: str
    body: str


class ExecNarrativeRequest(BaseModel):
    project_id: int


class ExecNarrativeResponse(BaseModel):
    narrative: str
