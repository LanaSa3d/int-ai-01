from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.api.conversations import get_activity_store, get_conversation_store, storage_error
from app.auth.dependencies import TrustedUserContext, get_trusted_user_context, require_membership
from app.conversations.activity import ActivityStore
from app.conversations.store import SupabaseConversationStore
from app.models.feedback import AuditEvent, FeedbackInput, FeedbackRecord

router = APIRouter()


@router.post(
    "/platforms/{platform_id}/conversations/{conversation_id}/messages/{message_id}/feedback",
    response_model=FeedbackRecord,
)
async def save_feedback(
    platform_id: str, conversation_id: UUID, message_id: UUID, body: FeedbackInput,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    conversations: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
    activity: Annotated[ActivityStore, Depends(get_activity_store)],
) -> FeedbackRecord:
    require_membership(context, platform_id, body.tenant_id)
    try:
        conversation = await conversations.get(
            conversation_id, context.user_id, platform_id, body.tenant_id
        )
        if not conversation or not any(
            message.id == message_id and message.role == "assistant"
            for message in conversation.messages
        ):
            raise HTTPException(
                status_code=404, detail="Assistant message not found in this workspace."
            )
        record = await activity.save_feedback(
            message_id, context.user_id, body.rating, body.comment
        )
        await activity.record(
            context.user_id, platform_id, body.tenant_id,
            "feedback", "recorded", conversation_id,
        )
        return record
    except httpx.HTTPError as error:
        raise storage_error(error) from error


@router.get("/platforms/{platform_id}/audit-events", response_model=list[AuditEvent])
async def list_audit_events(
    platform_id: str, tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    activity: Annotated[ActivityStore, Depends(get_activity_store)],
) -> list[AuditEvent]:
    membership = require_membership(context, platform_id, tenant_id)
    if membership.role_id != "platform_admin":
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    try:
        return await activity.list_audit(platform_id, tenant_id)
    except httpx.HTTPError as error:
        raise storage_error(error) from error
