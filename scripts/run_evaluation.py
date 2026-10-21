"""Run the synthetic local evaluation without printing or storing credentials."""

import asyncio
import json
import re
from pathlib import Path
from time import perf_counter
from uuid import UUID

import httpx

from app.ai.ollama import OllamaClient
from app.config.settings import get_settings
from app.rag.vector_retriever import SupabaseVectorRetriever, format_retrieval_query

ROOT = Path(__file__).resolve().parents[1]
ARABIC = re.compile(r"[\u0600-\u06ff]")


async def run() -> list[dict[str, object]]:
    settings = get_settings()
    cases = json.loads((ROOT / "evaluation/cases.json").read_text(encoding="utf-8"))
    accounts = json.loads(
        (ROOT / "frontend/public/demo-accounts.json").read_text(encoding="utf-8")
    )
    accounts_by_platform = {account["platform_id"]: account for account in accounts}
    ollama = OllamaClient(
        settings.ollama_base_url, settings.ollama_chat_model,
        settings.ollama_embedding_model, settings.ollama_timeout_seconds,
    )
    retriever = SupabaseVectorRetriever(
        settings.supabase_url, settings.supabase_publishable_key
    )
    results: list[dict[str, object]] = []
    async with httpx.AsyncClient(timeout=180) as client:
        sessions: dict[str, tuple[str, str]] = {}
        for platform, account in accounts_by_platform.items():
            login = await client.post(
                f"{settings.supabase_url}/auth/v1/token?grant_type=password",
                headers={"apikey": settings.supabase_publishable_key},
                json={"email": account["email"], "password": account["password"]},
            )
            login.raise_for_status()
            token = login.json()["access_token"]
            context = await client.get(
                "http://127.0.0.1:8000/api/v1/me/context",
                headers={"Authorization": f"Bearer {token}"},
            )
            context.raise_for_status()
            membership = next(
                item for item in context.json()["memberships"]
                if item["platform_id"] == platform
            )
            sessions[platform] = token, membership["tenant_id"]

        for case in cases:
            token, own_tenant = sessions[case["account"]]
            tenant = case.get("tenant_id", own_tenant)
            headers = {"Authorization": f"Bearer {token}"}
            similarity: float | None = None
            retrieved_document: str | None = None
            if case["kind"] == "chat":
                embedding = (await ollama.create_embeddings([
                    format_retrieval_query(case["question"])
                ]))[0]
                chunks = await retriever.search(
                    access_token=token, platform_id=case["platform"],
                    tenant_id=UUID(tenant), module=None,
                    query_embedding=embedding, top_k=settings.retrieval_top_k,
                )
                if chunks:
                    similarity = round(chunks[0].similarity, 4)
                    retrieved_document = chunks[0].document_name

            started = perf_counter()
            response = await client.post(
                f"http://127.0.0.1:8000/api/v1/platforms/{case['platform']}/chat/query",
                headers=headers,
                json={"question": case["question"], "language": case["language"],
                      "tenant_id": tenant},
            )
            elapsed_ms = round((perf_counter() - started) * 1000)
            body = response.json()
            expected_status = case.get("expected_status", 200)
            citation_names = [citation["document_name"] for citation in body.get("citations", [])]
            expected_document = case.get("expected_document")
            citation_valid = all(
                citation.get("document_name") and citation.get("version")
                and citation.get("page", 0) >= 1 and citation.get("section")
                for citation in body.get("citations", [])
            )
            expected_citation = (
                expected_document in citation_names if expected_document
                else len(citation_names) == 0
            )
            answer = body.get("answer", "")
            arabic_count = len(ARABIC.findall(answer))
            language_ok = (
                arabic_count >= 10 if case["language"] == "ar"
                else arabic_count < max(10, len(answer) // 4)
            ) if response.status_code == 200 else None
            passed = (
                response.status_code == expected_status
                and (response.status_code != 200 or (
                    body.get("fallback") == case["expected_fallback"]
                    and citation_valid and expected_citation and language_ok
                    and case.get("forbidden_document") not in citation_names
                ))
            )
            results.append({
                "id": case["id"], "passed": passed, "status": response.status_code,
                "fallback": body.get("fallback"), "retrieved_document": retrieved_document,
                "retrieval_similarity": similarity, "citations": citation_names,
                "citation_metadata_valid": citation_valid, "language_ok": language_ok,
                "response_ms": elapsed_ms,
            })
            print(f"{case['id']}: {'PASS' if passed else 'FAIL'} ({elapsed_ms} ms)")
    return results


if __name__ == "__main__":
    outcome = asyncio.run(run())
    destination = ROOT / "tmp/evaluation-results.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(outcome, indent=2), encoding="utf-8")
    passed = sum(1 for item in outcome if item["passed"] is True)
    print(f"{passed}/{len(outcome)} passed; results: {destination}")
