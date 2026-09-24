from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.ai.dependencies import get_ollama_client
from app.ai.ollama import OllamaClient
from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.models.chat import ChatAnswer, ChatQuestion, Citation
from app.rag.vector_retriever import SupabaseVectorRetriever, format_retrieval_query

router = APIRouter()
EMBEDDING_DIMENSIONS = 1024


def get_vector_retriever(request: Request) -> SupabaseVectorRetriever:
    settings = request.app.state.settings
    return SupabaseVectorRetriever(
        base_url=settings.supabase_url,
        publishable_key=settings.supabase_publishable_key,
    )


@router.post(
    "/platforms/{platform_id}/chat/query",
    response_model=ChatAnswer,
)
async def query_chat(
    platform_id: str,
    chat_question: ChatQuestion,
    request: Request,
    context: Annotated[TrustedUserContext, Depends(get_trusted_user_context)],
    ollama_client: Annotated[OllamaClient, Depends(get_ollama_client)],
    retriever: Annotated[SupabaseVectorRetriever, Depends(get_vector_retriever)],
) -> ChatAnswer:
    try:
        platform = request.app.state.platform_registry.get(platform_id)
    except KeyError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown platform: {platform_id}",
        ) from error

    require_membership(
        context=context,
        platform_id=platform_id,
        tenant_id=chat_question.tenant_id,
    )

    try:
        embeddings = await ollama_client.create_embeddings(
            [format_retrieval_query(chat_question.question)]
        )
        if len(embeddings) != 1 or len(embeddings[0]) != EMBEDDING_DIMENSIONS:
            raise ValueError("Unexpected question embedding size.")
        results = await retriever.search(
            access_token=context.access_token,
            platform_id=platform_id,
            tenant_id=chat_question.tenant_id,
            module=chat_question.module,
            query_embedding=embeddings[0],
            top_k=request.app.state.settings.retrieval_top_k,
        )
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local retrieval service could not process the question.",
        ) from error

    relevant_results = [
        result
        for result in results
        if result.similarity >= request.app.state.settings.retrieval_min_similarity
    ]
    if not relevant_results:
        fallback_message = (
            platform.fallback_message_ar
            if chat_question.language == "ar"
            else platform.fallback_message_en
        )
        return ChatAnswer(answer=fallback_message, citations=[], fallback=True)

    best_result = relevant_results[0]
    citations = [
        Citation(
            document_name=result.document_name,
            version=result.version,
            page=result.page_number,
            section=result.section,
        )
        for result in relevant_results
    ]
    return ChatAnswer(
        answer=best_result.content,
        citations=citations,
        fallback=False,
    )
