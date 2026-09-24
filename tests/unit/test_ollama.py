import json

import httpx
import pytest

from app.ai.ollama import OllamaClient


def build_client(handler: httpx.AsyncBaseTransport) -> OllamaClient:
    return OllamaClient(
        base_url="http://127.0.0.1:11434",
        chat_model="qwen3:8b",
        embedding_model="qwen3-embedding:0.6b",
        transport=handler,
    )


@pytest.mark.asyncio
async def test_generate_answer_uses_local_chat_model() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.url.path == "/api/chat"
        assert body["model"] == "qwen3:8b"
        assert body["think"] is False
        assert body["options"] == {"temperature": 0, "num_predict": 180}
        return httpx.Response(200, json={"message": {"content": "Grounded answer"}})

    client = build_client(httpx.MockTransport(respond))

    answer = await client.generate_answer("Use evidence only.", "Question and evidence")

    assert answer == "Grounded answer"


@pytest.mark.asyncio
async def test_create_embeddings_uses_local_embedding_model() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.url.path == "/api/embed"
        assert body == {
            "model": "qwen3-embedding:0.6b",
            "input": ["English text", "نص عربي"],
            "keep_alive": 0,
        }
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]})

    client = build_client(httpx.MockTransport(respond))

    embeddings = await client.create_embeddings(["English text", "نص عربي"])

    assert embeddings == [[0.1, 0.2], [0.3, 0.4]]
