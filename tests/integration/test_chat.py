from collections.abc import Sequence
from uuid import UUID

from fastapi.testclient import TestClient
from httpx import Response

from app.ai.dependencies import get_ollama_client
from app.api.chat import get_vector_retriever
from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app
from app.rag.vector_retriever import RetrievedChunk

client = TestClient(app)

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TENANT_A_ID = UUID("22222222-2222-2222-2222-222222222222")
TENANT_B_ID = UUID("33333333-3333-3333-3333-333333333333")


class FakeOllamaClient:
    async def create_embeddings(self, _texts: list[str]) -> list[list[float]]:
        return [[0.01] * 1024]

    async def generate_answer(self, _system_prompt: str, _user_prompt: str) -> str:
        return "Generated answer supported by the retrieved evidence."


class RefusingOllamaClient(FakeOllamaClient):
    async def generate_answer(self, _system_prompt: str, _user_prompt: str) -> str:
        return "INSUFFICIENT_EVIDENCE"


class RecordingOllamaClient(FakeOllamaClient):
    embedded_texts: list[str] = []
    user_prompt = ""

    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        type(self).embedded_texts = texts
        return await super().create_embeddings(texts)

    async def generate_answer(self, system_prompt: str, user_prompt: str) -> str:
        type(self).user_prompt = user_prompt
        return await super().generate_answer(system_prompt, user_prompt)


class FakeVectorRetriever:
    def __init__(self, results: list[RetrievedChunk]) -> None:
        self.results = results

    async def search(self, **_values: object) -> list[RetrievedChunk]:
        return self.results


IMTITHAL_RESULT = RetrievedChunk(
    content="Assign an approved user to the control and save the record.",
    document_name="Synthetic IMTITHAL Controls Guide",
    version="1.0",
    page_number=2,
    section="Assigning a Control Owner",
    similarity=0.81,
)
EMDAD_RESULT = RetrievedChunk(
    content="Enter the supplier details, review them, and save the supplier record.",
    document_name="Synthetic EMDAD Procurement Guide",
    version="1.0",
    page_number=2,
    section="Creating a New Supplier",
    similarity=0.84,
)


def send_authorized_question(
    platform_id: str,
    question: str,
    results: list[RetrievedChunk] | None = None,
    ollama_dependency: object = FakeOllamaClient,
    memberships: Sequence[Membership] | None = None,
    tenant_id: UUID = TENANT_A_ID,
    previous_questions: list[str] | None = None,
) -> Response:
    allowed_memberships = memberships or (
        Membership("imtithal", TENANT_A_ID, "platform_user"),
        Membership("emdad", TENANT_A_ID, "platform_user"),
    )

    async def trusted_context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER_ID,
            access_token="verified-token",
            memberships=tuple(allowed_memberships),
        )

    app.dependency_overrides[get_trusted_user_context] = trusted_context
    app.dependency_overrides[get_ollama_client] = ollama_dependency
    app.dependency_overrides[get_vector_retriever] = lambda: FakeVectorRetriever(results or [])
    try:
        return client.post(
            f"/api/v1/platforms/{platform_id}/chat/query",
            headers={"Authorization": "Bearer verified-token"},
            json={
                "question": question,
                "language": "en",
                "tenant_id": str(tenant_id),
                "previous_questions": previous_questions or [],
            },
        )
    finally:
        app.dependency_overrides.clear()


def test_imtithal_question_returns_retrieved_evidence_and_citation() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign a control owner?",
        results=[IMTITHAL_RESULT],
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["fallback"] is False
    assert response_body["answer"] == "Generated answer supported by the retrieved evidence."
    assert response_body["citations"] == [
        {
            "document_name": "Synthetic IMTITHAL Controls Guide",
            "version": "1.0",
            "page": 2,
            "section": "Assigning a Control Owner",
        }
    ]


def test_emdad_question_uses_emdad_retrieval_result() -> None:
    response = send_authorized_question(
        "emdad",
        "How do I create a supplier?",
        results=[EMDAD_RESULT],
    )

    assert response.status_code == 200
    assert response.json()["citations"][0]["document_name"] == (
        "Synthetic EMDAD Procurement Guide"
    )


def test_no_authorized_result_returns_platform_fallback() -> None:
    response = send_authorized_question("imtithal", "How do I create a supplier?")

    assert response.status_code == 200
    assert response.json() == {
        "answer": (
            "The available IMTITHAL documentation does not contain enough information "
            "to answer this question."
        ),
        "citations": [],
        "fallback": True,
    }


def test_low_similarity_result_returns_safe_fallback() -> None:
    low_similarity_result = RetrievedChunk(
        content="Unrelated evidence",
        document_name="Synthetic Guide",
        version="1.0",
        page_number=1,
        section="Overview",
        similarity=0.2,
    )
    response = send_authorized_question(
        "emdad",
        "What is the company vacation policy?",
        results=[low_similarity_result],
    )

    assert response.status_code == 200
    assert response.json()["fallback"] is True
    assert response.json()["citations"] == []


def test_model_insufficient_marker_becomes_controlled_fallback() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign a control owner?",
        results=[IMTITHAL_RESULT],
        ollama_dependency=RefusingOllamaClient,
    )

    assert response.status_code == 200
    assert response.json()["fallback"] is True
    assert response.json()["citations"] == []


def test_follow_up_uses_prior_question_only_as_context() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign it?",
        results=[IMTITHAL_RESULT],
        ollama_dependency=RecordingOllamaClient,
        previous_questions=["How do I assign a control owner?"],
    )

    assert response.status_code == 200
    assert "How do I assign a control owner?" in RecordingOllamaClient.embedded_texts[0]
    assert "How do I assign it?" in RecordingOllamaClient.embedded_texts[0]
    assert "<conversation_context>" in RecordingOllamaClient.user_prompt
    assert response.json()["citations"][0]["document_name"] == "Synthetic IMTITHAL Controls Guide"


def test_unrelated_question_does_not_mix_history_into_retrieval() -> None:
    response = send_authorized_question(
        "emdad",
        "How do I create a supplier?",
        results=[EMDAD_RESULT],
        ollama_dependency=RecordingOllamaClient,
        previous_questions=["How do I assign a control owner?"],
    )

    assert response.status_code == 200
    assert "How do I assign a control owner?" not in RecordingOllamaClient.embedded_texts[0]


def test_history_is_bounded() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign it?",
        previous_questions=["one", "two", "three", "four"],
    )

    assert response.status_code == 422


def test_chat_requires_authentication() -> None:
    response = client.post(
        "/api/v1/platforms/imtithal/chat/query",
        json={
            "question": "How do I assign a control owner?",
            "language": "en",
            "tenant_id": str(TENANT_A_ID),
        },
    )

    assert response.status_code == 401


def test_user_cannot_access_another_platform() -> None:
    response = send_authorized_question(
        "emdad",
        "How do I create a supplier?",
        results=[EMDAD_RESULT],
        memberships=(Membership("imtithal", TENANT_A_ID, "platform_user"),),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have access to this platform and tenant."


def test_user_cannot_access_another_tenant() -> None:
    response = send_authorized_question(
        "imtithal",
        "How do I assign a control owner?",
        results=[IMTITHAL_RESULT],
        memberships=(Membership("imtithal", TENANT_A_ID, "platform_user"),),
        tenant_id=TENANT_B_ID,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have access to this platform and tenant."
