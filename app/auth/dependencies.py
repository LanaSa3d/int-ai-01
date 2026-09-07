from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.supabase_access import Membership, SupabaseAccessClient

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class TrustedUserContext:
    user_id: UUID
    access_token: str
    memberships: tuple[Membership, ...]


async def get_trusted_user_context(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> TrustedUserContext:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid Supabase access token is required.",
        )

    settings = request.app.state.settings
    client = SupabaseAccessClient(
        base_url=settings.supabase_url,
        publishable_key=settings.supabase_publishable_key,
    )
    try:
        user_id = await client.verify_user(credentials.credentials)
        memberships = await client.list_memberships(credentials.credentials)
    except httpx.HTTPStatusError as error:
        if error.response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The Supabase access token is invalid or expired.",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Local Supabase is unavailable.",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Local Supabase is unavailable.",
        ) from error

    return TrustedUserContext(
        user_id=user_id,
        access_token=credentials.credentials,
        memberships=tuple(memberships),
    )


def require_membership(
    context: TrustedUserContext,
    platform_id: str,
    tenant_id: UUID,
) -> Membership:
    for membership in context.memberships:
        if membership.platform_id == platform_id and membership.tenant_id == tenant_id:
            return membership

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have access to this platform and tenant.",
    )
