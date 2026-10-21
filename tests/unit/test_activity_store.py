import json
from uuid import UUID

import httpx
import pytest

from app.conversations.activity import ActivityStore


@pytest.mark.asyncio
async def test_audit_payload_is_redacted() -> None:
    bodies: list[dict[str, object]] = []

    def capture(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(201, json={})

    store = ActivityStore("http://localhost:54321", "server-only", httpx.MockTransport(capture))
    await store.record(
        UUID(int=1), "imtithal", UUID(int=2), "answer", "answered", UUID(int=3),
    )
    assert set(bodies[0]) == {
        "actor_user_id", "platform_id", "tenant_id", "event_type", "result",
        "conversation_id", "duration_ms",
    }
    assert not any(field in bodies[0] for field in (
        "question", "prompt", "answer", "token", "document", "chunk"
    ))
