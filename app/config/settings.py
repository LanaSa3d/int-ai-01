from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="APP_",
        extra="ignore",
    )

    env: str = "development"
    log_level: str = "INFO"
    platform_config_dir: Path = Path("configs/platforms")
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_chat_model: str = "qwen3:8b"
    ollama_embedding_model: str = "qwen3-embedding:0.6b"
    ollama_timeout_seconds: float = 120.0
    retrieval_top_k: int = Field(default=5, ge=3, le=8)
    retrieval_min_similarity: float = Field(default=0.45, ge=0.0, le=1.0)
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_publishable_key: str = ""
    supabase_secret_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
