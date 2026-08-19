from pathlib import Path

import pytest

from app.config.platforms import PlatformRegistry

CONFIG_DIRECTORY = Path("configs/platforms")


def test_required_platforms_are_configured_separately() -> None:
    registry = PlatformRegistry.from_directory(CONFIG_DIRECTORY)

    assert registry.platform_ids == ["emdad", "imtithal"]
    assert registry.get("emdad").knowledge_namespace == "emdad"
    assert registry.get("imtithal").knowledge_namespace == "imtithal"


def test_unknown_platform_is_rejected() -> None:
    registry = PlatformRegistry.from_directory(CONFIG_DIRECTORY)

    with pytest.raises(KeyError, match="Unknown platform_id"):
        registry.get("unknown")
