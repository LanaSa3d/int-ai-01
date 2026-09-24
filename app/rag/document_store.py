from dataclasses import dataclass
from urllib.parse import quote
from uuid import UUID, uuid4

import httpx

from app.rag.chunking import DocumentChunk

STORAGE_BUCKET = "approved-documents"


@dataclass(frozen=True)
class StoredDocument:
    document_id: UUID
    version_id: UUID
    storage_path: str


class SupabaseDocumentStore:
    """Save one approved PDF and its chunks through the local Supabase APIs."""

    def __init__(
        self,
        base_url: str,
        secret_key: str,
        timeout_seconds: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.secret_key = secret_key
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def save(
        self,
        *,
        platform_id: str,
        tenant_id: UUID,
        title: str,
        module: str,
        allowed_roles: list[str],
        created_by: UUID,
        version: str,
        language: str,
        filename: str,
        pdf_content: bytes,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> StoredDocument:
        if len(embeddings) != len(chunks):
            raise ValueError("Each document chunk must have one embedding.")

        document_id = uuid4()
        version_id = uuid4()
        safe_filename = filename.replace("/", "_").replace("\\", "_")
        storage_path = (
            f"{platform_id}/{tenant_id}/{document_id}/{version_id}/{safe_filename}"
        )
        headers = {
            "apikey": self.secret_key,
            "Authorization": f"Bearer {self.secret_key}",
        }

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            storage_url = (
                f"/storage/v1/object/{STORAGE_BUCKET}/{quote(storage_path, safe='/')}"
            )
            upload_response = await client.post(
                storage_url,
                headers={**headers, "Content-Type": "application/pdf", "x-upsert": "false"},
                content=pdf_content,
            )
            upload_response.raise_for_status()

            try:
                database_response = await client.post(
                    "/rest/v1/rpc/save_ingested_document",
                    headers={**headers, "Content-Type": "application/json"},
                    json={
                        "p_document_id": str(document_id),
                        "p_version_id": str(version_id),
                        "p_platform_id": platform_id,
                        "p_tenant_id": str(tenant_id),
                        "p_title": title,
                        "p_module": module,
                        "p_allowed_roles": allowed_roles,
                        "p_created_by": str(created_by),
                        "p_version_label": version,
                        "p_language": language,
                        "p_storage_path": storage_path,
                        "p_chunks": [
                            {
                                "chunk_index": chunk.chunk_index,
                                "content": chunk.content,
                                "page_number": chunk.page_number,
                                "section": chunk.section,
                                "embedding": embedding,
                            }
                            for chunk, embedding in zip(chunks, embeddings, strict=True)
                        ],
                    },
                )
                database_response.raise_for_status()
            except (httpx.HTTPStatusError, httpx.RequestError):
                await client.delete(storage_url, headers=headers)
                raise

        return StoredDocument(document_id, version_id, storage_path)
