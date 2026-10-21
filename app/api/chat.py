import re
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.ai.dependencies import get_ollama_client
from app.ai.ollama import OllamaClient
from app.ai.prompts import (
    GROUNDING_SYSTEM_PROMPT,
    INSUFFICIENT_EVIDENCE,
    build_grounded_user_prompt,
)
from app.auth.dependencies import (
    TrustedUserContext,
    get_trusted_user_context,
    require_membership,
)
from app.models.chat import ChatAnswer, ChatQuestion, Citation
from app.rag.vector_retriever import SupabaseVectorRetriever, format_retrieval_query

router = APIRouter()
EMBEDDING_DIMENSIONS = 1024
MAX_EVIDENCE_CHUNKS = 3
SIMILARITY_MARGIN = 0.12
FOLLOW_UP_REFERENCE = re.compile(
    r"\b(it|its|this|that|these|those|them|their|same|previous|next)\b"
    r"|what about|ماذا عن|هذا|هذه|ذلك|تلك",
    re.IGNORECASE,
)


def retrieval_question(question: str, previous_questions: list[str]) -> str:
    if previous_questions and FOLLOW_UP_REFERENCE.search(question):
        return f"Previous question: {previous_questions[-1]}\nFollow-up question: {question}"
    return question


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
            [format_retrieval_query(retrieval_question(
                chat_question.question, chat_question.previous_questions
            ))]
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

    minimum_similarity = request.app.state.settings.retrieval_min_similarity
    if not results or results[0].similarity < minimum_similarity:
        fallback_message = (
            platform.fallback_message_ar
            if chat_question.language == "ar"
            else platform.fallback_message_en
        )
        return ChatAnswer(answer=fallback_message, citations=[], fallback=True)

    evidence_cutoff = max(
        minimum_similarity,
        results[0].similarity - SIMILARITY_MARGIN,
    )
    relevant_results = [
        result for result in results if result.similarity >= evidence_cutoff
    ][:MAX_EVIDENCE_CHUNKS]

    citations = [
        Citation(
            document_name=result.document_name,
            version=result.version,
            page=result.page_number,
            section=result.section,
        )
        for result in relevant_results
    ]
    try:
        generated_answer = await ollama_client.generate_answer(
            GROUNDING_SYSTEM_PROMPT,
            build_grounded_user_prompt(
                question=chat_question.question,
                language=chat_question.language,
                platform=platform,
                evidence=relevant_results,
                previous_questions=chat_question.previous_questions,
            ),
        )
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local answer model could not process the evidence.",
        ) from error

    if INSUFFICIENT_EVIDENCE in generated_answer.upper():
        fallback_message = (
            platform.fallback_message_ar
            if chat_question.language == "ar"
            else platform.fallback_message_en
        )
        return ChatAnswer(answer=fallback_message, citations=[], fallback=True)

    return ChatAnswer(answer=generated_answer, citations=citations, fallback=False)
