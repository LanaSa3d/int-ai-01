from collections.abc import Sequence

import httpx


class OllamaClient:
    """Send answer-generation and embedding requests to local Ollama models."""

    def __init__(
        self,
        base_url: str,
        chat_model: str,
        embedding_model: str,
        timeout_seconds: float = 120.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def generate_answer(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.chat_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_predict": 180},
        }
        data = await self._post("/api/chat", payload)
        message = data.get("message")
        if not isinstance(message, dict):
            raise ValueError("Ollama chat response is missing 'message'.")

        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Ollama chat response is missing answer text.")
        return content.strip()

    async def create_embeddings(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []

        data = await self._post(
            "/api/embed",
            {
                "model": self.embedding_model,
                "input": list(texts),
                "keep_alive": 0,
            },
        )
        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list):
            raise ValueError("Ollama embedding response is missing 'embeddings'.")

        result: list[list[float]] = []
        for embedding in embeddings:
            if not isinstance(embedding, list) or not all(
                isinstance(value, int | float) for value in embedding
            ):
                raise ValueError("Ollama returned an invalid embedding vector.")
            result.append([float(value) for value in embedding])
        return result

    async def _post(self, path: str, payload: dict[str, object]) -> dict[str, object]:
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            response = await client.post(path, json=payload)
            response.raise_for_status()

        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Ollama returned an invalid JSON response.")
        return data
