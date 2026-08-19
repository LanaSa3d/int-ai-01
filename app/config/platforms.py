from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field


class PlatformConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    platform_id: str = Field(pattern=r"^[a-z0-9_-]+$")
    platform_name: str
    assistant_name: str
    default_language: str = Field(pattern=r"^(ar|en)$")
    supported_languages: tuple[str, ...]
    knowledge_namespace: str
    allowed_modules: tuple[str, ...]
    terminology: dict[str, str]
    fallback_message_en: str
    fallback_message_ar: str


class PlatformRegistry:
    def __init__(self, configurations: dict[str, PlatformConfig]) -> None:
        if not configurations:
            raise ValueError("At least one platform configuration is required")
        self._configurations = configurations

    @classmethod
    def from_directory(cls, directory: Path) -> "PlatformRegistry":
        configurations: dict[str, PlatformConfig] = {}
        for config_path in sorted(directory.glob("*.yaml")):
            raw_config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
            configuration = PlatformConfig.model_validate(raw_config)
            if configuration.platform_id in configurations:
                raise ValueError(f"Duplicate platform_id: {configuration.platform_id}")
            configurations[configuration.platform_id] = configuration
        return cls(configurations)

    @property
    def platform_ids(self) -> list[str]:
        return sorted(self._configurations)

    def get(self, platform_id: str) -> PlatformConfig:
        try:
            return self._configurations[platform_id]
        except KeyError as error:
            raise KeyError(f"Unknown platform_id: {platform_id}") from error

