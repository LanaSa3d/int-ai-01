from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ChunkPreview(BaseModel):
    chunk_index: int = Field(ge=0)
    page_number: int = Field(ge=1)
    section: str
    word_count: int = Field(ge=1)


class DocumentUploadResult(BaseModel):
    document_id: UUID
    version_id: UUID
    filename: str
    title: str
    version: str
    language: Literal["ar", "en"]
    platform_id: str
    page_count: int = Field(ge=1)
    chunk_count: int = Field(ge=1)
    embedded_chunk_count: int = Field(ge=1)
    chunks: list[ChunkPreview]
    saved: bool = True
