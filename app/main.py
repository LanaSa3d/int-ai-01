from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.access import router as access_router
from app.api.activity import router as activity_router
from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.api.documents import router as documents_router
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
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173", "http://localhost:5173",
            "http://127.0.0.1:5174", "http://localhost:5174",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(health_router, prefix="/api/v1", tags=["service"])
    application.include_router(access_router, prefix="/api/v1", tags=["access"])
    application.include_router(chat_router, prefix="/api/v1", tags=["chat"])
    application.include_router(conversations_router, prefix="/api/v1", tags=["conversations"])
    application.include_router(activity_router, prefix="/api/v1", tags=["activity"])
    application.include_router(documents_router, prefix="/api/v1", tags=["documents"])
    return application


app = create_app()
