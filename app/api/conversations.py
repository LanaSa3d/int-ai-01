from time import perf_counter
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.ai.dependencies import get_ollama_client
from app.ai.ollama import OllamaClient
from app.api.chat import get_vector_retriever, query_chat
from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.conversations.activity import ActivityStore
from app.conversations.store import SupabaseConversationStore
from app.models.chat import ChatAnswer, ChatQuestion
from app.models.conversations import (
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
)
from app.rag.vector_retriever import SupabaseVectorRetriever

router = APIRouter()


def get_conversation_store(request: Request) -> SupabaseConversationStore:
    settings = request.app.state.settings
    if not settings.supabase_secret_key:
        raise HTTPException(status_code=503, detail="Conversation storage is not configured.")
    return SupabaseConversationStore(settings.supabase_url, settings.supabase_secret_key)


def get_activity_store(request: Request) -> ActivityStore:
    settings = request.app.state.settings
    if not settings.supabase_secret_key:
        raise HTTPException(status_code=503, detail="Activity storage is not configured.")
    return ActivityStore(settings.supabase_url, settings.supabase_secret_key)


def storage_error(error: httpx.HTTPError) -> HTTPException:
    return HTTPException(status_code=503, detail="Local conversation storage is unavailable.")


@router.post(
    "/platforms/{platform_id}/conversations",
    response_model=ConversationSummary,
    status_code=201,
)
async def create_conversation(
    platform_id: str,
    body: ConversationCreate,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    store: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
) -> ConversationSummary:
    require_membership(context, platform_id, body.tenant_id)
    try:
        return await store.create(context.user_id, platform_id, body.tenant_id)
    except httpx.HTTPError as error:
        raise storage_error(error) from error


@router.get(
    "/platforms/{platform_id}/conversations",
    response_model=list[ConversationSummary],
)
async def list_conversations(
    platform_id: str,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    store: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
) -> list[ConversationSummary]:
    require_membership(context, platform_id, tenant_id)
    try:
        return await store.list_conversations(context.user_id, platform_id, tenant_id)
    except httpx.HTTPError as error:
        raise storage_error(error) from error


@router.get(
    "/platforms/{platform_id}/conversations/{conversation_id}",
    response_model=ConversationDetail,
)
async def load_conversation(
    platform_id: str,
    conversation_id: UUID,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    store: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
) -> ConversationDetail:
    require_membership(context, platform_id, tenant_id)
    try:
        conversation = await store.get(conversation_id, context.user_id, platform_id, tenant_id)
    except httpx.HTTPError as error:
        raise storage_error(error) from error
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found in this workspace.")
    return conversation


@router.delete(
    "/platforms/{platform_id}/conversations/{conversation_id}",
    status_code=204,
)
async def delete_conversation(
    platform_id: str,
    conversation_id: UUID,
    tenant_id: UUID,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    store: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
    activity: Annotated[ActivityStore, Depends(get_activity_store)],
) -> Response:
    require_membership(context, platform_id, tenant_id)
    try:
        deleted = await store.delete(
            conversation_id, context.user_id, platform_id, tenant_id
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found in this workspace.")
        await activity.record(
            context.user_id, platform_id, tenant_id,
            "conversation_delete", "deleted", None, perf_counter(),
        )
    except httpx.HTTPError as error:
        raise storage_error(error) from error
    return Response(status_code=204)


@router.post(
    "/platforms/{platform_id}/conversations/{conversation_id}/query",
    response_model=ChatAnswer,
)
async def query_conversation(
    platform_id: str,
    conversation_id: UUID,
    chat_question: ChatQuestion,
    request: Request,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    ollama_client: Annotated[OllamaClient, Depends(get_ollama_client)],
    retriever: Annotated[SupabaseVectorRetriever, Depends(get_vector_retriever)],
    store: Annotated[SupabaseConversationStore, Depends(get_conversation_store)],
    activity: Annotated[ActivityStore, Depends(get_activity_store)],
) -> ChatAnswer:
    started_at = perf_counter()
    require_membership(context, platform_id, chat_question.tenant_id)
    try:
        conversation = await store.get(
            conversation_id, context.user_id, platform_id, chat_question.tenant_id
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found in this workspace.")
        previous_questions = await store.recent_questions(conversation_id)
    except httpx.HTTPError as error:
        raise storage_error(error) from error

    trusted_question = chat_question.model_copy(
        update={"previous_questions": previous_questions}
    )
    answer = await query_chat(
        platform_id, trusted_question, request, context, ollama_client, retriever
    )
    try:
        await store.save_exchange(
            conversation_id, context.user_id, platform_id, chat_question.tenant_id,
            chat_question.question, chat_question.language, answer,
        )
        await activity.record(
            context.user_id, platform_id, chat_question.tenant_id,
            "answer", "fallback" if answer.fallback else "answered",
            conversation_id, started_at,
        )
    except httpx.HTTPError as error:
        raise storage_error(error) from error
    return answer
