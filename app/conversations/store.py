from uuid import UUID

import httpx

from app.models.chat import ChatAnswer
from app.models.conversations import ConversationDetail, ConversationSummary


class SupabaseConversationStore:
    """Use server-side credentials only after FastAPI verifies workspace membership."""

    def __init__(
        self,
        base_url: str,
        secret_key: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.secret_key = secret_key
        self.transport = transport

    def _headers(self, *, return_rows: bool = False) -> dict[str, str]:
        headers = {
            "apikey": self.secret_key,
            "Authorization": f"Bearer {self.secret_key}",
        }
        if return_rows:
            headers["Prefer"] = "return=representation"
        return headers

    async def create(
        self, user_id: UUID, platform_id: str, tenant_id: UUID
    ) -> ConversationSummary:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.post(
                "/rest/v1/conversations",
                headers=self._headers(return_rows=True),
                json={
                    "user_id": str(user_id),
                    "platform_id": platform_id,
                    "tenant_id": str(tenant_id),
                },
            )
            response.raise_for_status()
        return ConversationSummary.model_validate(response.json()[0])

    async def list_conversations(
        self, user_id: UUID, platform_id: str, tenant_id: UUID
    ) -> list[ConversationSummary]:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.get(
                "/rest/v1/conversations",
                headers=self._headers(),
                params={
                    "select": "id,title,created_at,updated_at",
                    "user_id": f"eq.{user_id}",
                    "platform_id": f"eq.{platform_id}",
                    "tenant_id": f"eq.{tenant_id}",
                    "order": "updated_at.desc",
                },
            )
            response.raise_for_status()
        return [ConversationSummary.model_validate(row) for row in response.json()]

    async def get(
        self, conversation_id: UUID, user_id: UUID, platform_id: str, tenant_id: UUID
    ) -> ConversationDetail | None:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.get(
                "/rest/v1/conversations",
                headers=self._headers(),
                params={
                    "select": (
                        "id,title,created_at,updated_at,"
                        "messages(id,role,content,language,fallback,created_at,"
                        "citations(document_name,version,page,section),"
                        "feedback(id,message_id,rating,comment,updated_at))"
                    ),
                    "id": f"eq.{conversation_id}",
                    "user_id": f"eq.{user_id}",
                    "platform_id": f"eq.{platform_id}",
                    "tenant_id": f"eq.{tenant_id}",
                    "messages.order": "sequence_no.asc",
                },
            )
            response.raise_for_status()
        rows = response.json()
        return ConversationDetail.model_validate(rows[0]) if rows else None

    async def delete(
        self, conversation_id: UUID, user_id: UUID, platform_id: str, tenant_id: UUID
    ) -> bool:
        """Delete one conversation only when every trusted scope field matches."""
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.delete(
                "/rest/v1/conversations",
                headers=self._headers(return_rows=True),
                params={
                    "id": f"eq.{conversation_id}",
                    "user_id": f"eq.{user_id}",
                    "platform_id": f"eq.{platform_id}",
                    "tenant_id": f"eq.{tenant_id}",
                    "select": "id",
                },
            )
            response.raise_for_status()
        return bool(response.json())

    async def recent_questions(self, conversation_id: UUID) -> list[str]:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.get(
                "/rest/v1/messages",
                headers=self._headers(),
                params={
                    "select": "role,content",
                    "conversation_id": f"eq.{conversation_id}",
                    "order": "sequence_no.desc",
                    "limit": "6",
                },
            )
            response.raise_for_status()
        rows = response.json()
        return [row["content"] for row in reversed(rows) if row["role"] == "user"]

    async def save_exchange(
        self,
        conversation_id: UUID,
        user_id: UUID,
        platform_id: str,
        tenant_id: UUID,
        question: str,
        language: str,
        answer: ChatAnswer,
    ) -> None:
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport) as client:
            response = await client.post(
                "/rest/v1/rpc/save_conversation_exchange",
                headers=self._headers(),
                json={
                    "p_conversation_id": str(conversation_id),
                    "p_user_id": str(user_id),
                    "p_platform_id": platform_id,
                    "p_tenant_id": str(tenant_id),
                    "p_question": question,
                    "p_language": language,
                    "p_answer": answer.answer,
                    "p_fallback": answer.fallback,
                    "p_citations": [citation.model_dump() for citation in answer.citations],
                },
            )
            response.raise_for_status()
