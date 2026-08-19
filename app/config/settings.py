from functools import lru_cache
from pathlib import Path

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


@lru_cache
def get_settings() -> Settings:
    return Settings()

