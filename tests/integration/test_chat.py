from collections.abc import Sequence
from uuid import UUID

from fastapi.testclient import TestClient
from httpx import Response

from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app

client = TestClient(app)

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TENANT_A_ID = UUID("22222222-2222-2222-2222-222222222222")
TENANT_B_ID = UUID("33333333-3333-3333-3333-333333333333")


def send_authorized_question(
    platform_id: str,
    question: str,
    memberships: Sequence[Membership] | None = None,
    tenant_id: UUID = TENANT_A_ID,
) -> Response:
    allowed_memberships = memberships or (
        Membership("imtithal", TENANT_A_ID, "platform_user"),
        Membership("emdad", TENANT_A_ID, "platform_user"),
    )

    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=tuple(allowed_memberships),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    try:
        return client.post(
            f"/api/v1/platforms/{platform_id}/chat/query",
            headers={"Authorization": "Bearer verified-token"},
            json={
                "question": question,
                "language": "en",
                "tenant_id": str(tenant_id),
            },
        )
    finally:
        app.dependency_overrides.clear()


def test_imtithal_question_returns_grounded_answer_and_citation() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign a control owner?",
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["fallback"] is False
    assert response_body["answer"].startswith("Synthetic example:")
    assert response_body["citations"] == [
        {
            "document_name": "Synthetic IMTITHAL Controls Guide",
            "version": "1.0",
            "page": 3,
            "section": "Assigning a Control Owner",
        }
    ]


def test_emdad_question_uses_only_emdad_evidence() -> None:
    response = send_authorized_question(
        "emdad",
        "How do I create a supplier?",
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["fallback"] is False
    assert response_body["citations"][0]["document_name"] == (
        "Synthetic EMDAD Supplier Guide"
    )


def test_wrong_platform_question_returns_platform_fallback() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I create a supplier?",
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": (
            "The available IMTITHAL documentation does not contain enough information "
            "to answer this question."
        ),
        "citations": [],
        "fallback": True,
    }


def test_unsupported_question_returns_safe_fallback() -> None:
    response = send_authorized_question(
        "emdad",
        "What is the company vacation policy?",
    )

    assert response.status_code == 200
    assert response.json()["fallback"] is True
    assert response.json()["citations"] == []


def test_chat_requires_authentication() -> None:
    response = client.post(
        "/api/v1/platforms/imtithal/chat/query",
        json={
            "question": "How do I assign a control owner?",
            "language": "en",
            "tenant_id": str(TENANT_A_ID),
        },
    )

    assert response.status_code == 401


def test_user_cannot_access_another_platform() -> None:
    response = send_authorized_question(
        "emdad",
        "How do I create a supplier?",
        memberships=(Membership("imtithal", TENANT_A_ID, "platform_user"),),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have access to this platform and tenant."


def test_user_cannot_access_another_tenant() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign a control owner?",
        memberships=(Membership("imtithal", TENANT_A_ID, "platform_user"),),
        tenant_id=TENANT_B_ID,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have access to this platform and tenant."
