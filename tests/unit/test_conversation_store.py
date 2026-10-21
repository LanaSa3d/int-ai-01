import json
from uuid import UUID

import httpx
import pytest

from app.conversations.store import SupabaseConversationStore
from app.models.chat import ChatAnswer, Citation

USER = UUID("11111111-1111-1111-1111-111111111111")
TENANT = UUID("22222222-2222-2222-2222-222222222222")
CONVERSATION = UUID("44444444-4444-4444-4444-444444444444")


@pytest.mark.asyncio
async def test_detail_query_filters_user_platform_and_tenant() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=[])

    store = SupabaseConversationStore(
        "http://localhost:54321", "test-secret", httpx.MockTransport(respond)
    )
    result = await store.get(CONVERSATION, USER, "imtithal", TENANT)

    assert result is None
    params = captured[0].url.params
    assert params["id"] == f"eq.{CONVERSATION}"
    assert params["user_id"] == f"eq.{USER}"
    assert params["platform_id"] == "eq.imtithal"
    assert params["tenant_id"] == f"eq.{TENANT}"
    assert params["messages.order"] == "sequence_no.asc"


@pytest.mark.asyncio
async def test_follow_up_reads_only_last_six_messages() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=[
            {"role": "assistant", "content": "Latest answer"},
            {"role": "user", "content": "Latest question"},
            {"role": "assistant", "content": "Older answer"},
            {"role": "user", "content": "Older question"},
        ])

    store = SupabaseConversationStore(
        "http://localhost:54321", "test-secret", httpx.MockTransport(respond)
    )
    questions = await store.recent_questions(CONVERSATION)

    assert questions == ["Older question", "Latest question"]
    assert captured[0].url.params["limit"] == "6"
    assert captured[0].url.params["order"] == "sequence_no.desc"


@pytest.mark.asyncio
async def test_exchange_sends_verified_citations_to_atomic_rpc() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(204)

    store = SupabaseConversationStore(
        "http://localhost:54321", "test-secret", httpx.MockTransport(respond)
    )
    answer = ChatAnswer(
        answer="Assign the owner.", fallback=False,
        citations=[Citation(
            document_name="Synthetic IMTITHAL Controls Guide",
            version="1.0", page=2, section="Control Owners",
        )],
    )
    await store.save_exchange(
        CONVERSATION, USER, "imtithal", TENANT,
        "How do I assign a control owner?", "en", answer,
    )

    request = captured[0]
    payload = json.loads(request.content)
    assert request.url.path == "/rest/v1/rpc/save_conversation_exchange"
    assert payload["p_user_id"] == str(USER)
    assert payload["p_platform_id"] == "imtithal"
    assert payload["p_tenant_id"] == str(TENANT)
    assert payload["p_citations"][0]["page"] == 2
    assert "test-secret" not in request.content.decode()


@pytest.mark.asyncio
async def test_delete_filters_by_complete_trusted_scope() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=[{"id": str(CONVERSATION)}])

    store = SupabaseConversationStore(
        "http://localhost:54321", "test-secret", httpx.MockTransport(respond)
    )
    deleted = await store.delete(CONVERSATION, USER, "imtithal", TENANT)

    assert deleted is True
    request = captured[0]
    assert request.method == "DELETE"
    assert request.url.params["id"] == f"eq.{CONVERSATION}"
    assert request.url.params["user_id"] == f"eq.{USER}"
    assert request.url.params["platform_id"] == "eq.imtithal"
    assert request.url.params["tenant_id"] == f"eq.{TENANT}"
