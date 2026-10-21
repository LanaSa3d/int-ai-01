from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

import httpx

from app.models.feedback import AuditEvent, FeedbackRecord


class ActivityStore:
    def __init__(
        self, base_url: str, secret_key: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {"apikey": secret_key, "Authorization": f"Bearer {secret_key}"}
        self.transport = transport

    async def save_feedback(
        self, message_id: UUID, user_id: UUID, rating: int, comment: str | None
    ) -> FeedbackRecord:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.post(
                "/rest/v1/feedback",
                headers={
                    **self.headers,
                    "Prefer": "resolution=merge-duplicates,return=representation",
                },
                params={"on_conflict": "message_id"},
                json={
                    "message_id": str(message_id), "user_id": str(user_id),
                    "rating": rating, "comment": comment,
                    "updated_at": datetime.now(UTC).isoformat(),
                },
            )
            response.raise_for_status()
        return FeedbackRecord.model_validate(response.json()[0])

    async def list_audit(self, platform_id: str, tenant_id: UUID) -> list[AuditEvent]:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.get(
                "/rest/v1/audit_events", headers=self.headers,
                params={
                    "select": (
                        "id,actor_user_id,event_type,result,conversation_id,"
                        "duration_ms,created_at"
                    ),
                    "platform_id": f"eq.{platform_id}", "tenant_id": f"eq.{tenant_id}",
                    "order": "created_at.desc", "limit": "100",
                },
            )
            response.raise_for_status()
        return [AuditEvent.model_validate(row) for row in response.json()]

    async def record(
        self, user_id: UUID, platform_id: str, tenant_id: UUID,
        event_type: str, result: str, conversation_id: UUID | None,
        started_at: float | None = None,
    ) -> None:
        duration_ms = round((perf_counter() - started_at) * 1000) if started_at else None
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.post(
                "/rest/v1/audit_events", headers=self.headers,
                json={
                    "actor_user_id": str(user_id), "platform_id": platform_id,
                    "tenant_id": str(tenant_id), "event_type": event_type,
                    "result": result,
                    "conversation_id": str(conversation_id) if conversation_id else None,
                    "duration_ms": duration_ms,
                },
            )
            response.raise_for_status()
