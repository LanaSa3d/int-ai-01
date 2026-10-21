# System Architecture

## Design principles

- One shared engine is configured per platform rather than duplicated.
- Trusted identity context is resolved before the request reaches retrieval.
- Supabase keeps PostgreSQL records, authentication, uploaded files, and pgvector embeddings within one platform for the prototype.
- Embedding, vector-search, and LLM implementations sit behind interfaces so providers can be replaced.
- Citations are built from retrieved chunk metadata, not invented by the model.
- Unsupported evidence produces a controlled fallback rather than a speculative answer.

## Container view

```mermaid
flowchart LR
    User["Platform user"] --> UI["React chat interface"]
    Admin["Administrator"] --> AdminUI["React administration interface"]
    UI --> API["FastAPI service"]
    AdminUI --> API
    API --> Auth["JWT authentication and RBAC"]
    Auth --> Orchestrator["RAG orchestrator"]
    Orchestrator --> Retriever["Metadata-filtered retriever"]
    Retriever --> Database["Supabase PostgreSQL and pgvector"]
    Orchestrator --> Generator["LLM provider interface"]
    Orchestrator --> Audit["Redacted audit logging"]
    AdminUI --> Ingestion["Document ingestion service"]
    UI --> SupabaseAuth["Supabase Auth"]
    SupabaseAuth --> API
    Ingestion --> Storage["Supabase Storage"]
    Ingestion --> Database
```

## Trusted request flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as API
    participant T as Supabase token verifier
    participant R as Retriever
    participant G as Generator
    participant D as Database

    U->>A: Question, module, language, conversation ID
    A->>T: Verify bearer token
    T-->>A: verified user ID
    A->>D: Load platform, tenant, and role memberships
    D-->>A: Authorized trusted context
    A->>R: Query plus verified context
    R->>D: Similarity search with platform, tenant, and role filters
    D-->>R: Authorized chunks only
    R-->>A: Evidence and metadata
    alt Evidence is sufficient
        A->>G: System rules plus evidence plus question
        G-->>A: Grounded answer
        A-->>U: Answer and citations built from chunk metadata
    else Evidence is insufficient
        A-->>U: Platform-specific controlled fallback
    end
```

## Security boundary

The request body may specify the question, active module, answer language, and conversation identifier. It may not select its own user identity or grant itself platform, tenant, or role access. The user identity comes from a verified Supabase access token. Platform, tenant, and role access are then loaded from persisted membership records.

The vector search is implemented as a PostgreSQL function called through Supabase. It includes mandatory platform, tenant, role, optional module, and approved-version filters before similarity ranking. Document language is not used as a hard filter because an Arabic question must be able to retrieve approved English evidence, and vice versa. Retrieving broadly and filtering afterward is prohibited because unauthorized text would already have crossed the trust boundary.

Supabase Row Level Security is enabled on every exposed tenant-owned table. RLS is defense in depth; FastAPI must still perform authorization before starting ingestion, retrieval, evaluation, or administration operations.

## Stored conversations

The React interface creates or loads a conversation through FastAPI after sign-in. Each record
belongs to one verified user, platform, and tenant. A new question goes through the same
authorized RAG path, but the server loads only the last six stored messages for bounded follow-up
context; it does not trust a browser-supplied history list. Earlier questions are untrusted context,
never evidence or authorization. The server writes the question, grounded answer or fallback,
and citations derived from retrieved chunks in one SQL transaction. Direct user reads also pass
RLS on conversations, messages, and citations. Only the backend service credential can write them.

Feedback is scoped to a saved assistant message in the signed-in user's conversation. FastAPI
checks this relationship before using its server credential. The audit endpoint requires an
active platform-admin membership and returns only events for that platform and tenant. Audit
records contain IDs, event type, result, time, and duration, never prompts or answer contents.
The database rejects audit updates and deletes.

The old stateless chat endpoint remains for compatibility. Browser-only chats created before this
phase stay in a separate local-history list rather than being silently imported as verified records.

## Provider boundaries

The application will define three replaceable interfaces:

- `EmbeddingProvider`: converts text into multilingual vectors.
- `VectorRepository`: calls a Supabase PostgreSQL function that indexes and retrieves chunks with mandatory metadata filters.
- `LanguageModelProvider`: generates an answer from supplied evidence without controlling authorization.

The prototype uses local Ollama models: `qwen3-embedding:0.6b` for multilingual embeddings and `qwen3:8b` for grounded answers. Local Supabase pgvector performs filtered search. Automated tests use deterministic mock responses and do not require a running model. These model choices can be replaced later without changing authorization or retrieval logic.

## Multi-format ingestion

The administrator upload endpoint checks a trusted platform-admin membership before reading a
file. It accepts PDF, DOCX, UTF-8 TXT, and UTF-8 Markdown, with a 10 MB limit. A small extractor
turns each format into the same `DocumentPage` records used by the existing 700-word, 100-word
overlap chunker. PDF supplies physical page numbers; other formats use page 1, with DOCX and
Markdown headings supplying sections. Each chunk then follows the same local embedding, private
Storage upload, and transactional database save. Re-indexing dispatches by the stored filename
and uses the same extraction path. The document-version row records the actual file type.

## Initial data model

The relational design will include users, roles, platforms, tenants, platform memberships, platform configurations, documents, document versions, chunks, conversations, messages, citations, feedback, evaluation questions, evaluation results, and immutable audit events.

Every document version and chunk carries platform and tenant scope. Shared documents use an explicit shared scope rather than an absent tenant value.

## Key decisions

### Supabase with pgvector

Supabase is built on PostgreSQL and supports pgvector, so vector metadata remains close to authorization data and can be filtered in SQL before similarity results are returned. Supabase Auth, Storage, and Row Level Security reduce the amount of custom infrastructure while keeping the important logic visible in SQL and Python.

For development, Supabase runs locally through the Supabase CLI and Docker. The schema is stored as version-controlled SQL migrations so the same database design can later be reproduced in an approved company environment.

### Backend and frontend key usage

React receives only the Supabase URL and publishable key. The FastAPI service receives the backend secret through environment variables. The secret key is used only for narrowly scoped server-side operations because it can bypass Row Level Security. Normal user operations preserve the user's access token so RLS policies still apply.

### Direct orchestration before a RAG framework

The minimum pipeline will use small application-owned interfaces rather than depending deeply on LangChain or LlamaIndex. This keeps trusted-context enforcement visible and testable. A framework can be added behind those interfaces if it provides clear value.

### Synthetic sample knowledge bases

The repository will contain only synthetic IMTITHAL and EMDAD samples created for testing. Confidential company or customer documents must remain outside version control.
