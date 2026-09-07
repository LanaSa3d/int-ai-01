from uuid import UUID

from fastapi.testclient import TestClient

from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TENANT_ID = UUID("22222222-2222-2222-2222-222222222222")


def test_context_endpoint_requires_access_token() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/me/context")

    assert response.status_code == 401


def test_context_endpoint_returns_only_trusted_memberships() -> None:
    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=(
                Membership(
                    platform_id="imtithal",
                    tenant_id=TENANT_ID,
                    role_id="platform_user",
                ),
            ),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    client = TestClient(app)
    try:
        response = client.get(
            "/api/v1/me/context",
            headers={"Authorization": "Bearer verified-token"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "user_id": str(USER_ID),
        "memberships": [
            {
                "platform_id": "imtithal",
                "tenant_id": str(TENANT_ID),
                "role_id": "platform_user",
            }
        ],
    }
