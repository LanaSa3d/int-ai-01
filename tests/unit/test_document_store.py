import json
from uuid import UUID

import httpx
import pytest

from app.rag.chunking import DocumentChunk
from app.rag.document_store import SupabaseDocumentStore


@pytest.mark.asyncio
async def test_document_store_uploads_file_and_saves_metadata() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"ok": True})

    store = SupabaseDocumentStore(
        "http://supabase.test",
        "backend-secret",
        transport=httpx.MockTransport(respond),
    )
    result = await store.save(
        platform_id="imtithal",
        tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
        title="Controls Guide",
        module="Controls",
        allowed_roles=["platform_admin", "platform_user"],
        created_by=UUID("11111111-1111-1111-1111-111111111111"),
        version="1.0",
        language="en",
        filename="controls.pdf",
        file_type="pdf",
        file_content=b"pdf-content",
        chunks=[DocumentChunk(0, 2, "Assigning a Control Owner", "chunk text")],
        embeddings=[[0.1, 0.2]],
    )

    assert len(requests) == 2
    assert requests[0].url.path.startswith("/storage/v1/object/approved-documents/")
    assert requests[1].url.path == "/rest/v1/rpc/save_ingested_document"
    database_body = json.loads(requests[1].content)
    assert database_body["p_platform_id"] == "imtithal"
    assert database_body["p_allowed_roles"] == ["platform_admin", "platform_user"]
    assert database_body["p_chunks"][0]["page_number"] == 2
    assert database_body["p_chunks"][0]["embedding"] == [0.1, 0.2]
    assert database_body["p_file_type"] == "pdf"
    assert database_body["p_storage_path"] == result.storage_path


@pytest.mark.asyncio
async def test_document_store_removes_file_if_database_save_fails() -> None:
    methods: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        if request.url.path == "/rest/v1/rpc/save_ingested_document":
            return httpx.Response(500, json={"message": "database failed"})
        return httpx.Response(200, json={"ok": True})

    store = SupabaseDocumentStore(
        "http://supabase.test",
        "backend-secret",
        transport=httpx.MockTransport(respond),
    )

    with pytest.raises(httpx.HTTPStatusError):
        await store.save(
            platform_id="imtithal",
            tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
            title="Controls Guide",
            module="",
            allowed_roles=["platform_admin"],
            created_by=UUID("11111111-1111-1111-1111-111111111111"),
            version="1.0",
            language="en",
            filename="controls.pdf",
            file_type="pdf",
            file_content=b"pdf-content",
            chunks=[DocumentChunk(0, 2, "Section", "chunk text")],
            embeddings=[[0.1, 0.2]],
        )

    assert methods == ["POST", "POST", "DELETE"]


@pytest.mark.asyncio
async def test_document_store_requires_one_embedding_per_chunk() -> None:
    store = SupabaseDocumentStore("http://supabase.test", "backend-secret")

    with pytest.raises(ValueError, match="one embedding"):
        await store.save(
            platform_id="imtithal",
            tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
            title="Controls Guide",
            module="",
            allowed_roles=["platform_admin"],
            created_by=UUID("11111111-1111-1111-1111-111111111111"),
            version="1.0",
            language="en",
            filename="controls.pdf",
            file_type="pdf",
            file_content=b"pdf-content",
            chunks=[DocumentChunk(0, 2, "Section", "chunk text")],
            embeddings=[],
        )


@pytest.mark.asyncio
async def test_document_store_uses_docx_mime_and_type() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"ok": True})

    store = SupabaseDocumentStore(
        "http://supabase.test", "backend-secret", transport=httpx.MockTransport(respond)
    )
    await store.save(
        platform_id="imtithal",
        tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
        title="Controls Guide",
        module="Controls",
        allowed_roles=["platform_admin"],
        created_by=UUID("11111111-1111-1111-1111-111111111111"),
        version="1.0",
        language="ar",
        filename="controls.docx",
        file_type="docx",
        file_content=b"synthetic-docx",
        chunks=[DocumentChunk(0, 1, "الضوابط", "نص تجريبي")],
        embeddings=[[0.1, 0.2]],
    )

    assert requests[0].headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    body = json.loads(requests[1].content)
    assert body["p_file_type"] == "docx"
    assert body["p_language"] == "ar"
    assert body["p_chunks"][0]["section"] == "الضوابط"


@pytest.mark.asyncio
async def test_document_store_deletes_scoped_database_record_and_source_file() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, json=[{"storage_path": "imtithal/source.pdf"}])
        return httpx.Response(204)

    store = SupabaseDocumentStore(
        "http://supabase.test", "backend-secret", transport=httpx.MockTransport(respond)
    )
    await store.delete_document(
        document_id=UUID("44444444-4444-4444-4444-444444444444"),
        platform_id="imtithal",
        tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
    )

    assert [request.method for request in requests] == ["GET", "DELETE", "DELETE"]
    assert requests[1].url.path == "/rest/v1/documents"
    assert requests[2].url.path.endswith("/approved-documents/imtithal/source.pdf")
