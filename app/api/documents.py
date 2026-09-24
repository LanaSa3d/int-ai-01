from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from app.ai.ollama import OllamaClient
from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.models.documents import ChunkPreview, DocumentUploadResult
from app.rag.document_store import SupabaseDocumentStore
from app.rag.pdf_extractor import extract_pdf_chunks_from_bytes

router = APIRouter()
MAX_PDF_SIZE = 10 * 1024 * 1024
EMBEDDING_DIMENSIONS = 1024


def get_document_store(request: Request) -> SupabaseDocumentStore:
    settings = request.app.state.settings
    if not settings.supabase_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The backend Supabase secret key is not configured.",
        )
    return SupabaseDocumentStore(settings.supabase_url, settings.supabase_secret_key)


def get_embedding_client(request: Request) -> OllamaClient:
    settings = request.app.state.settings
    return OllamaClient(
        base_url=settings.ollama_base_url,
        chat_model=settings.ollama_chat_model,
        embedding_model=settings.ollama_embedding_model,
        timeout_seconds=settings.ollama_timeout_seconds,
    )


@router.post(
    "/platforms/{platform_id}/documents",
    response_model=DocumentUploadResult,
)
async def upload_document(
    platform_id: str,
    request: Request,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    tenant_id: Annotated[UUID, Form()],
    title: Annotated[str, Form(min_length=1, max_length=200)],
    version: Annotated[str, Form(min_length=1, max_length=50)],
    language: Annotated[Literal["ar", "en"], Form()],
    file: Annotated[UploadFile, File()],
    document_store: Annotated[SupabaseDocumentStore, Depends(get_document_store)],
    embedding_client: Annotated[OllamaClient, Depends(get_embedding_client)],
    module: Annotated[str, Form(max_length=100)] = "",
    access_level: Annotated[Literal["all_users", "admins_only"], Form()] = "all_users",
) -> DocumentUploadResult:
    """Validate, chunk, and save one administrator-uploaded PDF."""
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

    clean_title = title.strip()
    clean_version = version.strip()
    if not clean_title or not clean_version:
        raise HTTPException(status_code=422, detail="Title and version cannot be blank.")

    try:
        chunks = extract_pdf_chunks_from_bytes(pdf_content, filename)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    try:
        embeddings = await embedding_client.create_embeddings(
            [chunk.content for chunk in chunks]
        )
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local embedding model could not process this document.",
        ) from error

    if len(embeddings) != len(chunks) or any(
        len(embedding) != EMBEDDING_DIMENSIONS for embedding in embeddings
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local embedding model returned an unexpected vector size.",
        )

    allowed_roles = ["platform_admin"]
    if access_level == "all_users":
        allowed_roles.append("platform_user")

    try:
        stored_document = await document_store.save(
            platform_id=platform_id,
            tenant_id=tenant_id,
            title=clean_title,
            module=module.strip(),
            allowed_roles=allowed_roles,
            created_by=context.user_id,
            version=clean_version,
            language=language,
            filename=filename,
            pdf_content=pdf_content,
            chunks=chunks,
            embeddings=embeddings,
        )
    except (httpx.HTTPStatusError, httpx.RequestError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase could not save the document. Please try again.",
        ) from error

    return DocumentUploadResult(
        document_id=stored_document.document_id,
        version_id=stored_document.version_id,
        filename=filename,
        title=clean_title,
        version=clean_version,
        language=language,
        platform_id=platform_id,
        page_count=len({chunk.page_number for chunk in chunks}),
        chunk_count=len(chunks),
        embedded_chunk_count=len(embeddings),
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
