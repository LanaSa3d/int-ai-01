from io import BytesIO
from pathlib import Path
from uuid import UUID

from docx import Document
from fastapi.testclient import TestClient

from app.ai.dependencies import get_ollama_client
from app.api.conversations import get_activity_store
from app.api.documents import get_document_store
from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app
from app.rag.document_store import (
    DocumentVersionSummary,
    StoredDocument,
    StoredDocumentSource,
)

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TENANT_ID = UUID("22222222-2222-2222-2222-222222222222")
PDF_PATH = "sample_data/documents/imtithal/synthetic_imtithal_controls_guide_v1.0.pdf"
DOCUMENT_ID = UUID("44444444-4444-4444-4444-444444444444")
VERSION_ID = UUID("55555555-5555-5555-5555-555555555555")


class FakeDocumentStore:
    saved_values: dict[str, object] = {}

    async def save(self, **_values: object) -> StoredDocument:
        type(self).saved_values = _values
        return StoredDocument(DOCUMENT_ID, VERSION_ID, "synthetic/path.pdf")

    async def list_versions(self, **_values: object) -> list[DocumentVersionSummary]:
        return [
            DocumentVersionSummary(
                document_id=DOCUMENT_ID,
                version_id=VERSION_ID,
                title="Synthetic IMTITHAL Controls Guide",
                module="Controls",
                version="1.0",
                language="en",
                file_type="pdf",
                status="approved",
                chunk_count=3,
            )
        ]

    async def retire_document(self, **_values: object) -> None:
        return None

    async def delete_document(self, **_values: object) -> None:
        return None

    async def load_source(self, **_values: object) -> StoredDocumentSource:
        return StoredDocumentSource(
            version_id=VERSION_ID,
            language="en",
            file_type="pdf",
            storage_path="synthetic/controls.pdf",
            filename="controls.pdf",
            content=Path(PDF_PATH).read_bytes(),
        )

    async def replace_chunks(self, **_values: object) -> int:
        return 3


class FakeEmbeddingClient:
    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        return [[0.01] * 1024 for _text in texts]


class WrongSizeEmbeddingClient:
    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        return [[0.01, 0.02] for _text in texts]


class FakeActivityStore:
    recorded_values: tuple[object, ...] = ()

    async def record(self, *values: object, **_named: object) -> None:
        type(self).recorded_values = values


def upload_document(
    role_id: str,
    embedding_dependency: object = FakeEmbeddingClient,
    filename: str = "controls.pdf",
    content: bytes | None = None,
):
    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=(Membership("imtithal", TENANT_ID, role_id),),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    app.dependency_overrides[get_document_store] = FakeDocumentStore
    app.dependency_overrides[get_ollama_client] = embedding_dependency
    try:
        return TestClient(app).post(
            "/api/v1/platforms/imtithal/documents",
            headers={"Authorization": "Bearer verified-token"},
            data={
                "tenant_id": str(TENANT_ID),
                "title": "Synthetic IMTITHAL Controls Guide",
                "version": "1.0",
                "language": "en",
            },
            files={
                "file": (filename, content if content is not None else Path(PDF_PATH).read_bytes())
            },
        )
    finally:
        app.dependency_overrides.clear()


def test_platform_admin_can_save_uploaded_pdf() -> None:
    response = upload_document("platform_admin")

    assert response.status_code == 200
    body = response.json()
    assert body["document_id"] == str(DOCUMENT_ID)
    assert body["version_id"] == str(VERSION_ID)
    assert body["platform_id"] == "imtithal"
    assert body["page_count"] == 3
    assert body["chunk_count"] == 3
    assert body["embedded_chunk_count"] == 3
    assert body["saved"] is True
    assert body["file_type"] == "pdf"
    assert body["chunks"][1]["section"] == "Assigning a Control Owner"


def test_platform_user_cannot_upload_documents() -> None:
    response = upload_document("platform_user")

    assert response.status_code == 403
    assert response.json()["detail"] == "Only a platform administrator can manage documents."


def test_document_is_not_saved_when_embedding_size_is_wrong() -> None:
    response = upload_document("platform_admin", WrongSizeEmbeddingClient)

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The local embedding model returned an unexpected vector size."
    )


def test_admin_can_upload_docx_txt_and_markdown() -> None:
    document = Document()
    document.add_heading("Assigning a Control Owner", level=1)
    document.add_paragraph("Assign an approved user to the control.")
    docx_content = BytesIO()
    document.save(docx_content)

    cases = [
        ("controls.docx", docx_content.getvalue(), "docx", "Assigning a Control Owner"),
        ("controls.txt", "إسناد مالك الضابط".encode(), "txt", "controls"),
        ("controls.md", b"# Controls\nAssign an approved owner.", "md", "Controls"),
    ]
    for filename, content, file_type, section in cases:
        response = upload_document("platform_admin", filename=filename, content=content)
        assert response.status_code == 200
        assert response.json()["file_type"] == file_type
        assert response.json()["chunks"][0]["section"] == section
        assert FakeDocumentStore.saved_values["file_type"] == file_type
        assert FakeDocumentStore.saved_values["file_content"] == content


def test_upload_rejects_unknown_empty_oversize_and_unreadable_files() -> None:
    for filename, content, expected_status in [
        ("controls.exe", b"not a document", 415),
        ("controls.txt", b"", 400),
        ("controls.txt", b"a" * (10 * 1024 * 1024 + 1), 413),
        ("controls.docx", b"not a zip", 400),
        ("controls.txt", b"\xff", 400),
    ]:
        response = upload_document("platform_admin", filename=filename, content=content)
        assert response.status_code == expected_status


def set_admin_overrides() -> None:
    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=(Membership("imtithal", TENANT_ID, "platform_admin"),),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    app.dependency_overrides[get_document_store] = FakeDocumentStore
    app.dependency_overrides[get_ollama_client] = FakeEmbeddingClient
    app.dependency_overrides[get_activity_store] = FakeActivityStore


def test_admin_can_list_document_versions() -> None:
    set_admin_overrides()
    try:
        response = TestClient(app).get(
            f"/api/v1/platforms/imtithal/documents?tenant_id={TENANT_ID}",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["title"] == "Synthetic IMTITHAL Controls Guide"
    assert response.json()[0]["chunk_count"] == 3


def test_admin_can_retire_document() -> None:
    set_admin_overrides()
    try:
        response = TestClient(app).post(
            f"/api/v1/platforms/imtithal/documents/{DOCUMENT_ID}/retire?tenant_id={TENANT_ID}",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["message"] == "Document retired successfully."


def test_admin_can_permanently_delete_document_with_audit_event() -> None:
    set_admin_overrides()
    try:
        response = TestClient(app).delete(
            f"/api/v1/platforms/imtithal/documents/{DOCUMENT_ID}?tenant_id={TENANT_ID}",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["message"] == "Document permanently deleted."
    assert FakeActivityStore.recorded_values[3:5] == ("document_delete", "deleted")


def test_admin_can_reindex_document_version() -> None:
    set_admin_overrides()
    try:
        response = TestClient(app).post(
            f"/api/v1/platforms/imtithal/document-versions/{VERSION_ID}/reindex"
            f"?tenant_id={TENANT_ID}",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "message": "Document version re-indexed successfully.",
        "chunk_count": 3,
    }


def test_admin_can_reindex_markdown_with_section_metadata() -> None:
    class MarkdownStore(FakeDocumentStore):
        async def load_source(self, **_values: object) -> StoredDocumentSource:
            return StoredDocumentSource(
                version_id=VERSION_ID,
                language="en",
                file_type="md",
                storage_path="synthetic/controls.md",
                filename="controls.md",
                content=b"# Controls\nAssign an approved owner.",
            )

        async def replace_chunks(self, **values: object) -> int:
            chunks = values["chunks"]
            assert isinstance(chunks, list)
            assert chunks[0].section == "Controls"
            return len(chunks)

    set_admin_overrides()
    app.dependency_overrides[get_document_store] = MarkdownStore
    try:
        response = TestClient(app).post(
            f"/api/v1/platforms/imtithal/document-versions/{VERSION_ID}/reindex"
            f"?tenant_id={TENANT_ID}",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["chunk_count"] == 1
