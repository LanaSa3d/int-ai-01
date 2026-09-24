from typing import Literal

from pydantic import BaseModel, Field


class ChunkPreview(BaseModel):
    chunk_index: int = Field(ge=0)
    page_number: int = Field(ge=1)
    section: str
    word_count: int = Field(ge=1)


class DocumentUploadPreview(BaseModel):
    filename: str
    title: str
    version: str
    language: Literal["ar", "en"]
    platform_id: str
    page_count: int = Field(ge=1)
    chunk_count: int = Field(ge=1)
    chunks: list[ChunkPreview]
    saved: bool = False
