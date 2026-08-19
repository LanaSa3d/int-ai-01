from typing import Any

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready(request: Request) -> dict[str, Any]:
    platform_registry = request.app.state.platform_registry
    return {
        "status": "ready",
        "configured_platforms": platform_registry.platform_ids,
    }

