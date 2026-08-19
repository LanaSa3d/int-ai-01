from fastapi import FastAPI

from app.api.health import router as health_router
from app.config.platforms import PlatformRegistry
from app.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    platform_registry = PlatformRegistry.from_directory(settings.platform_config_dir)

    application = FastAPI(
        title="APTWatch Platform-Aware RAG API",
        version="0.1.0",
        description="Secure multilingual RAG service for configured APTWatch platforms.",
    )
    application.state.settings = settings
    application.state.platform_registry = platform_registry
    application.include_router(health_router, prefix="/api/v1", tags=["service"])
    return application


app = create_app()

