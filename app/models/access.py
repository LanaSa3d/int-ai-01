from uuid import UUID

from pydantic import BaseModel


class MembershipResponse(BaseModel):
    platform_id: str
    tenant_id: UUID
    role_id: str


class UserContextResponse(BaseModel):
    user_id: UUID
    memberships: list[MembershipResponse]
