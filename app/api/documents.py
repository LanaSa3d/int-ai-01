from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from app.ai.dependencies import get_ollama_client
from app.ai.ollama import OllamaClient
from app.api.conversations import get_activity_store
from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.conversations.activity import ActivityStore
from app.models.documents import (
    ChunkPreview,
    DocumentActionResult,
    DocumentUploadResult,
    DocumentVersionItem,
)
from app.rag.document_extractor import document_file_type, extract_document_chunks_from_bytes
from app.rag.document_store import SupabaseDocumentStore

router = APIRouter()
MAX_DOCUMENT_SIZE = 10 * 1024 * 1024
EMBEDDING_DIMENSIONS = 1024


def get_document_store(request: Request) -> SupabaseDocumentStore:
    settings = request.app.state.settings
    if not settings.supabase_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The backend Supabase secret key is not configured.",
        )
    return SupabaseDocumentStore(settings.supabase_url, settings.supabase_secret_key)


def require_platform_admin(
    context: TrustedUserContext,
    platform_id: str,
    tenant_id: UUID,
) -> None:
    membership = require_membership(context, platform_id, tenant_id)
    if membership.role_id != "platform_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a platform administrator can manage documents.",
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
    embedding_client: Annotated[OllamaClient, Depends(get_ollama_client)],
    module: Annotated[str, Form(max_length=100)] = "",
    access_level: Annotated[Literal["all_users", "admins_only"], Form()] = "all_users",
) -> DocumentUploadResult:
    """Validate, chunk, and save one administrator-uploaded document."""
    try:
        request.app.state.platform_registry.get(platform_id)
    except KeyError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown platform: {platform_id}",
        ) from error

    require_platform_admin(context, platform_id, tenant_id)

    filename = file.filename or "uploaded"
    try:
        file_type = document_file_type(filename)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(error),
        ) from error

    file_content = await file.read(MAX_DOCUMENT_SIZE + 1)
    if not file_content:
        raise HTTPException(status_code=400, detail="The uploaded document is empty.")
    if len(file_content) > MAX_DOCUMENT_SIZE:
        raise HTTPException(status_code=413, detail="The document must be 10 MB or smaller.")

    clean_title = title.strip()
    clean_version = version.strip()
    if not clean_title or not clean_version:
        raise HTTPException(status_code=422, detail="Title and version cannot be blank.")

    try:
        chunks = extract_document_chunks_from_bytes(file_content, filename)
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
            file_type=file_type,
            file_content=file_content,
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
        file_type=file_type,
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


@router.get(
    "/platforms/{platform_id}/documents",
    response_model=list[DocumentVersionItem],
)
async def list_documents(
    platform_id: str,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    document_store: Annotated[SupabaseDocumentStore, Depends(get_document_store)],
) -> list[DocumentVersionItem]:
    require_platform_admin(context, platform_id, tenant_id)
    try:
        versions = await document_store.list_versions(
            platform_id=platform_id,
            tenant_id=tenant_id,
        )
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase could not load the document list.",
        ) from error
    return [DocumentVersionItem.model_validate(version.__dict__) for version in versions]


@router.post(
    "/platforms/{platform_id}/documents/{document_id}/retire",
    response_model=DocumentActionResult,
)
async def retire_document(
    platform_id: str,
    document_id: UUID,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    document_store: Annotated[SupabaseDocumentStore, Depends(get_document_store)],
) -> DocumentActionResult:
    require_platform_admin(context, platform_id, tenant_id)
    try:
        await document_store.retire_document(
            document_id=document_id,
            platform_id=platform_id,
            tenant_id=tenant_id,
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (httpx.HTTPStatusError, httpx.RequestError) as error:
        raise HTTPException(
            status_code=503,
            detail="Supabase could not retire the document.",
        ) from error
    return DocumentActionResult(message="Document retired successfully.")


@router.delete(
    "/platforms/{platform_id}/documents/{document_id}",
    response_model=DocumentActionResult,
)
async def delete_document(
    platform_id: str,
    document_id: UUID,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    document_store: Annotated[SupabaseDocumentStore, Depends(get_document_store)],
    activity: Annotated[ActivityStore, Depends(get_activity_store)],
) -> DocumentActionResult:
    """Permanently delete one document inside the administrator's trusted scope."""
    require_platform_admin(context, platform_id, tenant_id)
    try:
        await document_store.delete_document(
            document_id=document_id,
            platform_id=platform_id,
            tenant_id=tenant_id,
        )
        await activity.record(
            context.user_id,
            platform_id,
            tenant_id,
            "document_delete",
            "deleted",
            None,
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (httpx.HTTPStatusError, httpx.RequestError) as error:
        raise HTTPException(
            status_code=503,
            detail="Supabase could not permanently delete the document.",
        ) from error
    return DocumentActionResult(message="Document permanently deleted.")


@router.post(
    "/platforms/{platform_id}/document-versions/{version_id}/reindex",
    response_model=DocumentActionResult,
)
async def reindex_document_version(
    platform_id: str,
    version_id: UUID,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    document_store: Annotated[SupabaseDocumentStore, Depends(get_document_store)],
    embedding_client: Annotated[OllamaClient, Depends(get_ollama_client)],
) -> DocumentActionResult:
    require_platform_admin(context, platform_id, tenant_id)
    try:
        source = await document_store.load_source(
            version_id=version_id,
            platform_id=platform_id,
            tenant_id=tenant_id,
        )
        chunks = extract_document_chunks_from_bytes(source.content, source.filename)
        embeddings = await embedding_client.create_embeddings(
            [chunk.content for chunk in chunks]
        )
        if len(embeddings) != len(chunks) or any(
            len(embedding) != EMBEDDING_DIMENSIONS for embedding in embeddings
        ):
            raise ValueError("Unexpected embedding result.")
        chunk_count = await document_store.replace_chunks(
            version_id=version_id,
            language=source.language,
            chunks=chunks,
            embeddings=embeddings,
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="The document could not be re-indexed.",
        ) from error
    return DocumentActionResult(
        message="Document version re-indexed successfully.",
        chunk_count=chunk_count,
    )
