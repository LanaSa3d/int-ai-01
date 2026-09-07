from dataclasses import dataclass
from uuid import UUID

import httpx


@dataclass(frozen=True)
class Membership:
    platform_id: str
    tenant_id: UUID
    role_id: str


class SupabaseAccessClient:
    """Ask local Supabase to verify a user and return that user's memberships."""

    def __init__(
        self,
        base_url: str,
        publishable_key: str,
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.publishable_key = publishable_key
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def verify_user(self, access_token: str) -> UUID:
        data = await self._get("/auth/v1/user", access_token)
        if not isinstance(data, dict):
            raise ValueError("Supabase user response must be an object.")
        user_id = data.get("id")
        if not isinstance(user_id, str):
            raise ValueError("Supabase user response is missing the user ID.")
        return UUID(user_id)

    async def list_memberships(self, access_token: str) -> list[Membership]:
        data = await self._get(
            "/rest/v1/platform_memberships",
            access_token,
            params={
                "select": "platform_id,tenant_id,role_id",
                "is_active": "eq.true",
            },
        )
        if not isinstance(data, list):
            raise ValueError("Supabase membership response must be a list.")

        memberships: list[Membership] = []
        for row in data:
            if not isinstance(row, dict):
                raise ValueError("Supabase returned an invalid membership.")
            platform_id = row.get("platform_id")
            tenant_id = row.get("tenant_id")
            role_id = row.get("role_id")
            if (
                not isinstance(platform_id, str)
                or not isinstance(tenant_id, str)
                or not isinstance(role_id, str)
            ):
                raise ValueError("Supabase returned an incomplete membership.")
            memberships.append(
                Membership(
                    platform_id=platform_id,
                    tenant_id=UUID(tenant_id),
                    role_id=role_id,
                )
            )
        return memberships

    async def _get(
        self,
        path: str,
        access_token: str,
        params: dict[str, str] | None = None,
    ) -> object:
        headers = {
            "apikey": self.publishable_key,
            "Authorization": f"Bearer {access_token}",
        }
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            response = await client.get(path, headers=headers, params=params)
            response.raise_for_status()
        return response.json()
