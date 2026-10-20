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
    file_type: Literal["pdf", "docx", "txt", "md"]
    platform_id: str
    page_count: int = Field(ge=1)
    chunk_count: int = Field(ge=1)
    embedded_chunk_count: int = Field(ge=1)
    chunks: list[ChunkPreview]
    saved: bool = True


class DocumentVersionItem(BaseModel):
    document_id: UUID
    version_id: UUID
    title: str
    module: str | None
    version: str
    language: str
    file_type: str
    status: str
    chunk_count: int = Field(ge=0)


class DocumentActionResult(BaseModel):
    message: str
    chunk_count: int | None = Field(default=None, ge=0)
