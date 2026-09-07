import json
from uuid import UUID

import httpx
import pytest

from app.auth.supabase_access import SupabaseAccessClient

USER_ID = "11111111-1111-1111-1111-111111111111"
TENANT_ID = "22222222-2222-2222-2222-222222222222"


@pytest.mark.asyncio
async def test_verifies_user_and_reads_memberships_with_same_token() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer user-token"
        assert request.headers["apikey"] == "local-publishable-key"
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        if request.url.path == "/rest/v1/platform_memberships":
            assert request.url.params["is_active"] == "eq.true"
            return httpx.Response(
                200,
                json=[
                    {
                        "platform_id": "imtithal",
                        "tenant_id": TENANT_ID,
                        "role_id": "platform_user",
                    }
                ],
            )
        return httpx.Response(404)

    client = SupabaseAccessClient(
        base_url="http://127.0.0.1:54321",
        publishable_key="local-publishable-key",
        transport=httpx.MockTransport(respond),
    )

    user_id = await client.verify_user("user-token")
    memberships = await client.list_memberships("user-token")

    assert user_id == UUID(USER_ID)
    assert memberships[0].platform_id == "imtithal"
    assert memberships[0].tenant_id == UUID(TENANT_ID)
    assert memberships[0].role_id == "platform_user"


@pytest.mark.asyncio
async def test_rejects_invalid_user_response() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=json.dumps({"email": "missing-id@example.test"}))

    client = SupabaseAccessClient(
        base_url="http://127.0.0.1:54321",
        publishable_key="local-publishable-key",
        transport=httpx.MockTransport(respond),
    )

    with pytest.raises(ValueError, match="missing the user ID"):
        await client.verify_user("user-token")
