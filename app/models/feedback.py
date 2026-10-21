from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class FeedbackInput(BaseModel):
    tenant_id: UUID
    rating: Literal[-1, 1]
    comment: str | None = Field(default=None, max_length=500)


class FeedbackRecord(BaseModel):
    id: UUID
    message_id: UUID
    rating: Literal[-1, 1]
    comment: str | None
    updated_at: datetime


class AuditEvent(BaseModel):
    id: int
    actor_user_id: UUID | None
    event_type: Literal["answer", "feedback", "conversation_delete", "document_delete"]
    result: Literal["answered", "fallback", "recorded", "deleted"]
    conversation_id: UUID | None
    duration_ms: int | None
    created_at: datetime
