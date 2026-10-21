from datetime import UTC, datetime
from uuid import UUID

from fastapi.testclient import TestClient

from app.api.conversations import get_activity_store, get_conversation_store
from app.auth.dependencies import TrustedUserContext, get_trusted_user_context
from app.auth.supabase_access import Membership
from app.main import app
from app.models.conversations import ConversationDetail, ConversationMessage
from app.models.feedback import FeedbackRecord

client = TestClient(app)
USER = UUID("11111111-1111-1111-1111-111111111111")
TENANT = UUID("22222222-2222-2222-2222-222222222222")
CONVERSATION = UUID("44444444-4444-4444-4444-444444444444")
MESSAGE = UUID("55555555-5555-5555-5555-555555555555")
NOW = datetime.now(UTC)


class FakeConversations:
    async def get(self, conversation_id: UUID, user_id: UUID, platform_id: str, tenant_id: UUID):
        if (conversation_id, user_id, platform_id, tenant_id) != (
            CONVERSATION, USER, "imtithal", TENANT
        ):
            return None
        return ConversationDetail(
            id=CONVERSATION, title="A question", created_at=NOW, updated_at=NOW,
            messages=[ConversationMessage(
                id=MESSAGE, role="assistant", content="A verified answer",
                language="en", fallback=False,
            )],
        )


class FakeActivity:
    recorded: list[tuple[object, ...]] = []

    async def save_feedback(
        self, message_id: UUID, user_id: UUID, rating: int, comment: str | None
    ):
        assert (message_id, user_id) == (MESSAGE, USER)
        return FeedbackRecord(
            id=UUID("66666666-6666-6666-6666-666666666666"), message_id=message_id,
            rating=rating, comment=comment, updated_at=NOW,
        )

    async def record(self, *args: object) -> None:
        self.recorded.append(args)

    async def list_audit(self, platform_id: str, tenant_id: UUID):
        assert (platform_id, tenant_id) == ("imtithal", TENANT)
        return []


def setup(role: str = "platform_user") -> None:
    async def context() -> TrustedUserContext:
        return TrustedUserContext(
            user_id=USER, access_token="verified-token",
            memberships=(Membership("imtithal", TENANT, role),),
        )

    app.dependency_overrides[get_trusted_user_context] = context
    app.dependency_overrides[get_conversation_store] = FakeConversations
    app.dependency_overrides[get_activity_store] = FakeActivity


def test_feedback_requires_own_assistant_message_and_scope() -> None:
    setup()
    FakeActivity.recorded = []
    try:
        url = f"/api/v1/platforms/imtithal/conversations/{CONVERSATION}/messages/{MESSAGE}/feedback"
        response = client.post(
            url, json={"tenant_id": str(TENANT), "rating": 1, "comment": "Clear"}
        )
        assert response.status_code == 200
        assert response.json()["rating"] == 1
        assert FakeActivity.recorded[0][4] == "recorded"
        wrong_message = client.post(
            url.replace(str(MESSAGE), str(UUID(int=7))),
            json={"tenant_id": str(TENANT), "rating": -1},
        )
        assert wrong_message.status_code == 404
        wrong_platform = client.post(
            url.replace("imtithal", "emdad"),
            json={"tenant_id": str(TENANT), "rating": 1},
        )
        assert wrong_platform.status_code == 403
        bad_rating = client.post(
            url, json={"tenant_id": str(TENANT), "rating": 5}
        )
        assert bad_rating.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_audit_view_is_admin_only() -> None:
    url = f"/api/v1/platforms/imtithal/audit-events?tenant_id={TENANT}"
    setup()
    try:
        assert client.get(url).status_code == 403
    finally:
        app.dependency_overrides.clear()
    setup("platform_admin")
    try:
        response = client.get(url)
        assert response.status_code == 200
        assert response.json() == []
    finally:
        app.dependency_overrides.clear()
