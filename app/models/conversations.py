from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.chat import Citation
from app.models.feedback import FeedbackRecord


class ConversationCreate(BaseModel):
    tenant_id: UUID


class ConversationSummary(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationMessage(BaseModel):
    id: UUID
    role: Literal["user", "assistant"]
    content: str
    language: Literal["ar", "en"]
    fallback: bool | None = None
    citations: list[Citation] = Field(default_factory=list)
    feedback: FeedbackRecord | None = None


class ConversationDetail(ConversationSummary):
    messages: list[ConversationMessage]
