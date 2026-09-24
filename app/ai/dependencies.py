from fastapi import Request

from app.ai.ollama import OllamaClient


def get_ollama_client(request: Request) -> OllamaClient:
    settings = request.app.state.settings
    return OllamaClient(
        base_url=settings.ollama_base_url,
        chat_model=settings.ollama_chat_model,
        embedding_model=settings.ollama_embedding_model,
        timeout_seconds=settings.ollama_timeout_seconds,
    )
