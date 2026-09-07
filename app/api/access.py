from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.models.access import MembershipResponse, UserContextResponse

router = APIRouter()


@router.get("/me/context", response_model=UserContextResponse)
async def read_my_context(
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
) -> UserContextResponse:
    return UserContextResponse(
        user_id=context.user_id,
        memberships=[
            MembershipResponse(
                platform_id=membership.platform_id,
                tenant_id=membership.tenant_id,
                role_id=membership.role_id,
            )
            for membership in context.memberships
        ],
    )
