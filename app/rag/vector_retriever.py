from dataclasses import dataclass
from uuid import UUID

import httpx

RETRIEVAL_INSTRUCTION = (
    "Given a question about enterprise software procedures, retrieve relevant "
    "documentation passages that answer the question"
)


def format_retrieval_query(question: str) -> str:
    """Use Qwen3 Embedding's query-side instruction format."""
    return f"Instruct: {RETRIEVAL_INSTRUCTION}\n Query:{question}"


@dataclass(frozen=True)
class RetrievedChunk:
    content: str
    document_name: str
    version: str
    page_number: int
    section: str
    similarity: float


class SupabaseVectorRetriever:
    """Run the authorized pgvector search using the signed-in user's token."""

    def __init__(
        self,
        base_url: str,
        publishable_key: str,
        timeout_seconds: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.publishable_key = publishable_key
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def search(
        self,
        *,
        access_token: str,
        platform_id: str,
        tenant_id: UUID,
        module: str | None,
        query_embedding: list[float],
        top_k: int,
    ) -> list[RetrievedChunk]:
        headers = {
            "apikey": self.publishable_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "p_platform_id": platform_id,
            "p_tenant_id": str(tenant_id),
            "p_module": module,
            "p_query_embedding": query_embedding,
            "p_match_count": top_k,
        }

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            response = await client.post(
                "/rest/v1/rpc/search_authorized_chunks",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        if not isinstance(data, list):
            raise ValueError("Supabase vector search returned an invalid response.")

        return [self._parse_chunk(row) for row in data]

    @staticmethod
    def _parse_chunk(row: object) -> RetrievedChunk:
        if not isinstance(row, dict):
            raise ValueError("Supabase vector search returned an invalid chunk.")
        try:
            return RetrievedChunk(
                content=str(row["content"]),
                document_name=str(row["document_name"]),
                version=str(row["version_label"]),
                page_number=int(row["page_number"]),
                section=str(row["section"]),
                similarity=float(row["similarity"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Supabase vector search returned incomplete chunk data.") from error
