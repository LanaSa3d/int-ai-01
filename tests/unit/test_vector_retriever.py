import json
from uuid import UUID

import httpx
import pytest

from app.rag.vector_retriever import SupabaseVectorRetriever, format_retrieval_query


def test_retrieval_query_uses_qwen_instruction_format() -> None:
    formatted = format_retrieval_query("كيف أنشئ مورداً جديداً؟")

    assert formatted.startswith("Instruct: Given a question")
    assert formatted.endswith("Query:كيف أنشئ مورداً جديداً؟")


@pytest.mark.asyncio
async def test_vector_search_sends_security_filters_and_top_k() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.url.path == "/rest/v1/rpc/search_authorized_chunks"
        assert request.headers["authorization"] == "Bearer verified-user-token"
        assert body["p_platform_id"] == "imtithal"
        assert body["p_tenant_id"] == "22222222-2222-2222-2222-222222222222"
        assert body["p_module"] == "Controls"
        assert body["p_match_count"] == 5
        return httpx.Response(
            200,
            json=[
                {
                    "content": "Grounded evidence",
                    "document_name": "Controls Guide",
                    "version_label": "1.0",
                    "page_number": 2,
                    "section": "Control Owner",
                    "similarity": 0.82,
                }
            ],
        )

    retriever = SupabaseVectorRetriever(
        "http://supabase.test",
        "publishable-key",
        transport=httpx.MockTransport(respond),
    )
    results = await retriever.search(
        access_token="verified-user-token",
        platform_id="imtithal",
        tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
        module="Controls",
        query_embedding=[0.1, 0.2],
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].document_name == "Controls Guide"
    assert results[0].similarity == 0.82


@pytest.mark.asyncio
async def test_vector_search_rejects_incomplete_database_result() -> None:
    def respond(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"content": "Missing citation fields"}])

    retriever = SupabaseVectorRetriever(
        "http://supabase.test",
        "publishable-key",
        transport=httpx.MockTransport(respond),
    )

    with pytest.raises(ValueError, match="incomplete chunk"):
        await retriever.search(
            access_token="verified-user-token",
            platform_id="imtithal",
            tenant_id=UUID("22222222-2222-2222-2222-222222222222"),
            module=None,
            query_embedding=[0.1, 0.2],
            top_k=5,
        )
