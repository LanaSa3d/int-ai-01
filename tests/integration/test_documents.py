from uuid import UUID

from fastapi.testclient import TestClient

from app.api.documents import get_document_store
from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app
from app.rag.document_store import StoredDocument

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TENANT_ID = UUID("22222222-2222-2222-2222-222222222222")
PDF_PATH = "sample_data/documents/imtithal/synthetic_imtithal_controls_guide_v1.0.pdf"
DOCUMENT_ID = UUID("44444444-4444-4444-4444-444444444444")
VERSION_ID = UUID("55555555-5555-5555-5555-555555555555")


class FakeDocumentStore:
    async def save(self, **_values: object) -> StoredDocument:
        return StoredDocument(DOCUMENT_ID, VERSION_ID, "synthetic/path.pdf")


def upload_document(role_id: str):
    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=(Membership("imtithal", TENANT_ID, role_id),),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    app.dependency_overrides[get_document_store] = FakeDocumentStore
    try:
        with open(PDF_PATH, "rb") as pdf_file:
            return TestClient(app).post(
                "/api/v1/platforms/imtithal/documents",
                headers={"Authorization": "Bearer verified-token"},
                data={
                    "tenant_id": str(TENANT_ID),
                    "title": "Synthetic IMTITHAL Controls Guide",
                    "version": "1.0",
                    "language": "en",
                },
                files={"file": ("controls.pdf", pdf_file, "application/pdf")},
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
    assert body["saved"] is True
    assert body["chunks"][1]["section"] == "Assigning a Control Owner"


def test_platform_user_cannot_upload_documents() -> None:
    response = upload_document("platform_user")

    assert response.status_code == 403
    assert response.json()["detail"] == "Only a platform administrator can upload documents."
