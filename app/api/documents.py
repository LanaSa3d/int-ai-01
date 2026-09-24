from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.models.documents import ChunkPreview, DocumentUploadPreview
from app.rag.pdf_extractor import extract_pdf_chunks_from_bytes

router = APIRouter()
MAX_PDF_SIZE = 10 * 1024 * 1024


@router.post(
    "/platforms/{platform_id}/documents/preview",
    response_model=DocumentUploadPreview,
)
async def preview_document_upload(
    platform_id: str,
    request: Request,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    tenant_id: Annotated[UUID, Form()],
    title: Annotated[str, Form(min_length=1, max_length=200)],
    version: Annotated[str, Form(min_length=1, max_length=50)],
    language: Annotated[Literal["ar", "en"], Form()],
    file: Annotated[UploadFile, File()],
) -> DocumentUploadPreview:
    """Validate and chunk one admin-uploaded PDF before database storage is added."""
    try:
        request.app.state.platform_registry.get(platform_id)
    except KeyError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown platform: {platform_id}",
        ) from error

    membership = require_membership(context, platform_id, tenant_id)
    if membership.role_id != "platform_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a platform administrator can upload documents.",
        )

    filename = file.filename or "uploaded.pdf"
    if not filename.casefold().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF files are supported in this phase.",
        )

    pdf_content = await file.read(MAX_PDF_SIZE + 1)
    if not pdf_content:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
    if len(pdf_content) > MAX_PDF_SIZE:
        raise HTTPException(status_code=413, detail="The PDF must be 10 MB or smaller.")

    try:
        chunks = extract_pdf_chunks_from_bytes(pdf_content, filename)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return DocumentUploadPreview(
        filename=filename,
        title=title,
        version=version,
        language=language,
        platform_id=platform_id,
        page_count=len({chunk.page_number for chunk in chunks}),
        chunk_count=len(chunks),
        chunks=[
            ChunkPreview(
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                section=chunk.section,
                word_count=len(chunk.content.split()),
            )
            for chunk in chunks
        ],
    )
