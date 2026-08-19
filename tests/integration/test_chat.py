from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_imtithal_question_returns_grounded_answer_and_citation() -> None:
    response = client.post(
        "/api/v1/platforms/imtithal/chat/query",
        json={"question": "How do I assign a control owner?", "language": "en"},
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["fallback"] is False
    assert response_body["answer"].startswith("Synthetic example:")
    assert response_body["citations"] == [
        {
            "document_name": "Synthetic IMTITHAL Controls Guide",
            "version": "1.0",
            "page": 3,
            "section": "Assigning a Control Owner",
        }
    ]


def test_emdad_question_uses_only_emdad_evidence() -> None:
    response = client.post(
        "/api/v1/platforms/emdad/chat/query",
        json={"question": "How do I create a supplier?", "language": "en"},
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["fallback"] is False
    assert response_body["citations"][0]["document_name"] == (
        "Synthetic EMDAD Supplier Guide"
    )


def test_wrong_platform_question_returns_platform_fallback() -> None:
    response = client.post(
        "/api/v1/platforms/imtithal/chat/query",
        json={"question": "How do I create a supplier?", "language": "en"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": (
            "The available IMTITHAL documentation does not contain enough information "
            "to answer this question."
        ),
        "citations": [],
        "fallback": True,
    }


def test_unsupported_question_returns_safe_fallback() -> None:
    response = client.post(
        "/api/v1/platforms/emdad/chat/query",
        json={"question": "What is the company vacation policy?", "language": "en"},
    )

    assert response.status_code == 200
    assert response.json()["fallback"] is True
    assert response.json()["citations"] == []
