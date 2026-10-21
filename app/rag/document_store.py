from dataclasses import dataclass
from urllib.parse import quote
from uuid import UUID, uuid4

import httpx

from app.rag.chunking import DocumentChunk
from app.rag.document_extractor import CONTENT_TYPES

STORAGE_BUCKET = "approved-documents"


@dataclass(frozen=True)
class StoredDocument:
    document_id: UUID
    version_id: UUID
    storage_path: str


@dataclass(frozen=True)
class DocumentVersionSummary:
    document_id: UUID
    version_id: UUID
    title: str
    module: str | None
    version: str
    language: str
    file_type: str
    status: str
    chunk_count: int


@dataclass(frozen=True)
class StoredDocumentSource:
    version_id: UUID
    language: str
    file_type: str
    storage_path: str
    filename: str
    content: bytes


class SupabaseDocumentStore:
    """Save an approved document and its chunks through the local Supabase APIs."""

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
        file_type: str,
        file_content: bytes,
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
                headers={**headers, "Content-Type": CONTENT_TYPES[file_type], "x-upsert": "false"},
                content=file_content,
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
                        "p_file_type": file_type,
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

    async def list_versions(
        self,
        *,
        platform_id: str,
        tenant_id: UUID,
    ) -> list[DocumentVersionSummary]:
        headers = self._headers()
        params = {
            "select": (
                "id,title,module,document_versions("
                "id,version_label,language,file_type,approval_status,document_chunks(count))"
            ),
            "platform_id": f"eq.{platform_id}",
            "tenant_id": f"eq.{tenant_id}",
            "order": "created_at.desc",
        }
        async with self._client() as client:
            response = await client.get("/rest/v1/documents", headers=headers, params=params)
            response.raise_for_status()

        data = response.json()
        if not isinstance(data, list):
            raise ValueError("Supabase returned an invalid document list.")

        summaries: list[DocumentVersionSummary] = []
        for document in data:
            if not isinstance(document, dict):
                raise ValueError("Supabase returned an invalid document record.")
            versions = document.get("document_versions")
            if not isinstance(versions, list):
                raise ValueError("Supabase returned invalid document versions.")
            for version in versions:
                summaries.append(self._parse_version_summary(document, version))
        return summaries

    async def retire_document(
        self,
        *,
        document_id: UUID,
        platform_id: str,
        tenant_id: UUID,
    ) -> None:
        headers = self._headers()
        async with self._client() as client:
            check = await client.get(
                "/rest/v1/documents",
                headers=headers,
                params={
                    "select": "id",
                    "id": f"eq.{document_id}",
                    "platform_id": f"eq.{platform_id}",
                    "tenant_id": f"eq.{tenant_id}",
                },
            )
            check.raise_for_status()
            if not check.json():
                raise KeyError("Document not found in this platform and tenant.")

            response = await client.patch(
                "/rest/v1/document_versions",
                headers={**headers, "Content-Type": "application/json"},
                params={"document_id": f"eq.{document_id}"},
                json={"approval_status": "retired"},
            )
            response.raise_for_status()

    async def delete_document(
        self,
        *,
        document_id: UUID,
        platform_id: str,
        tenant_id: UUID,
    ) -> None:
        """Permanently delete one scoped document and its stored source files."""
        headers = self._headers()
        async with self._client() as client:
            lookup = await client.get(
                "/rest/v1/document_versions",
                headers=headers,
                params={
                    "select": "storage_path,documents!inner(id,platform_id,tenant_id)",
                    "documents.id": f"eq.{document_id}",
                    "documents.platform_id": f"eq.{platform_id}",
                    "documents.tenant_id": f"eq.{tenant_id}",
                },
            )
            lookup.raise_for_status()
            rows = lookup.json()
            if not isinstance(rows, list) or not rows:
                raise KeyError("Document not found in this platform and tenant.")

            storage_paths = [str(row["storage_path"]) for row in rows]
            database_response = await client.delete(
                "/rest/v1/documents",
                headers=headers,
                params={
                    "id": f"eq.{document_id}",
                    "platform_id": f"eq.{platform_id}",
                    "tenant_id": f"eq.{tenant_id}",
                },
            )
            database_response.raise_for_status()

            for storage_path in storage_paths:
                storage_response = await client.delete(
                    f"/storage/v1/object/{STORAGE_BUCKET}/{quote(storage_path, safe='/')}",
                    headers=headers,
                )
                if storage_response.status_code != 404:
                    storage_response.raise_for_status()

    async def load_source(
        self,
        *,
        version_id: UUID,
        platform_id: str,
        tenant_id: UUID,
    ) -> StoredDocumentSource:
        headers = self._headers()
        params = {
            "select": "id,language,file_type,storage_path,documents!inner(platform_id,tenant_id)",
            "id": f"eq.{version_id}",
            "documents.platform_id": f"eq.{platform_id}",
            "documents.tenant_id": f"eq.{tenant_id}",
            "limit": "1",
        }
        async with self._client() as client:
            metadata_response = await client.get(
                "/rest/v1/document_versions",
                headers=headers,
                params=params,
            )
            metadata_response.raise_for_status()
            rows = metadata_response.json()
            if not isinstance(rows, list) or not rows:
                raise KeyError("Document version not found in this platform and tenant.")
            row = rows[0]
            if not isinstance(row, dict):
                raise ValueError("Supabase returned invalid document source metadata.")

            storage_path = str(row["storage_path"])
            download_response = await client.get(
                f"/storage/v1/object/{STORAGE_BUCKET}/{quote(storage_path, safe='/')}",
                headers=headers,
            )
            download_response.raise_for_status()

        return StoredDocumentSource(
            version_id=UUID(str(row["id"])),
            language=str(row["language"]),
            file_type=str(row["file_type"]),
            storage_path=storage_path,
            filename=storage_path.rsplit("/", maxsplit=1)[-1],
            content=download_response.content,
        )

    async def replace_chunks(
        self,
        *,
        version_id: UUID,
        language: str,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("Each document chunk must have one embedding.")
        payload = {
            "p_version_id": str(version_id),
            "p_language": language,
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
        }
        async with self._client() as client:
            response = await client.post(
                "/rest/v1/rpc/replace_document_version_chunks",
                headers={**self._headers(), "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
        result = response.json()
        if not isinstance(result, int):
            raise ValueError("Supabase returned an invalid re-index result.")
        return result

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self.secret_key,
            "Authorization": f"Bearer {self.secret_key}",
        }

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self.transport,
        )

    @staticmethod
    def _parse_version_summary(
        document: dict[object, object],
        version: object,
    ) -> DocumentVersionSummary:
        if not isinstance(version, dict):
            raise ValueError("Supabase returned an invalid document version.")
        counts = version.get("document_chunks")
        chunk_count = 0
        if isinstance(counts, list) and counts and isinstance(counts[0], dict):
            chunk_count = int(counts[0].get("count", 0))
        try:
            module = document.get("module")
            return DocumentVersionSummary(
                document_id=UUID(str(document["id"])),
                version_id=UUID(str(version["id"])),
                title=str(document["title"]),
                module=str(module) if module is not None else None,
                version=str(version["version_label"]),
                language=str(version["language"]),
                file_type=str(version["file_type"]),
                status=str(version["approval_status"]),
                chunk_count=chunk_count,
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Supabase returned incomplete document metadata.") from error
