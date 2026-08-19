from dataclasses import dataclass
from typing import Literal

from app.config.platforms import PlatformConfig
from app.models.chat import ChatAnswer, Citation

Language = Literal["ar", "en"]


@dataclass(frozen=True)
class SyntheticPassage:
    platform_id: str
    language: Language
    keywords: tuple[str, ...]
    content: str
    document_name: str
    version: str
    page: int
    section: str


SYNTHETIC_PASSAGES = (
    SyntheticPassage(
        platform_id="imtithal",
        language="en",
        keywords=("control owner", "assign owner"),
        content=(
            "Synthetic example: assign a control owner by selecting an approved user "
            "for the control record and saving the updated record."
        ),
        document_name="Synthetic IMTITHAL Controls Guide",
        version="1.0",
        page=3,
        section="Assigning a Control Owner",
    ),
    SyntheticPassage(
        platform_id="emdad",
        language="en",
        keywords=("create supplier", "create a supplier", "new supplier", "add supplier"),
        content=(
            "Synthetic example: create a supplier record by entering its name, reference "
            "number, and contact information, then save the record."
        ),
        document_name="Synthetic EMDAD Supplier Guide",
        version="1.0",
        page=5,
        section="Creating a Supplier",
    ),
)


def find_passage(
    question: str,
    platform_id: str,
    language: Language,
) -> SyntheticPassage | None:
    normalized_question = question.casefold()

    for passage in SYNTHETIC_PASSAGES:
        if passage.platform_id != platform_id or passage.language != language:
            continue

        question_matches_passage = any(
            keyword in normalized_question for keyword in passage.keywords
        )
        if question_matches_passage:
            return passage

    return None


def answer_question(
    question: str,
    language: Language,
    platform: PlatformConfig,
) -> ChatAnswer:
    passage = find_passage(question, platform.platform_id, language)

    if passage is None:
        fallback_message = (
            platform.fallback_message_ar
            if language == "ar"
            else platform.fallback_message_en
        )
        return ChatAnswer(answer=fallback_message, citations=[], fallback=True)

    citation = Citation(
        document_name=passage.document_name,
        version=passage.version,
        page=passage.page,
        section=passage.section,
    )
    return ChatAnswer(answer=passage.content, citations=[citation], fallback=False)
