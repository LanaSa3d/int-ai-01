from fastapi import APIRouter, HTTPException, Request, status

from app.models.chat import ChatAnswer, ChatQuestion
from app.rag.simple_rag import answer_question

router = APIRouter()


@router.post(
    "/platforms/{platform_id}/chat/query",
    response_model=ChatAnswer,
)
async def query_chat(
    platform_id: str,
    chat_question: ChatQuestion,
    request: Request,
) -> ChatAnswer:
    try:
        platform = request.app.state.platform_registry.get(platform_id)
    except KeyError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown platform: {platform_id}",
        ) from error

    return answer_question(
        question=chat_question.question,
        language=chat_question.language,
        platform=platform,
    )
