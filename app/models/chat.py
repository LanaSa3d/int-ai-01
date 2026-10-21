from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatQuestion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)
    language: Literal["ar", "en"] = "en"
    tenant_id: UUID
    module: str | None = Field(default=None, max_length=100)
    previous_questions: list[Annotated[str, Field(min_length=1, max_length=2000)]] = Field(
        default_factory=list, max_length=3
    )


class Citation(BaseModel):
    document_name: str
    version: str
    page: int = Field(ge=1)
    section: str


class ChatAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    fallback: bool
