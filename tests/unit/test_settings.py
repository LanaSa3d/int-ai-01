from app.config.settings import Settings


def test_default_retrieval_top_k_is_five() -> None:
    settings = Settings(_env_file=None)

    assert settings.retrieval_top_k == 5
