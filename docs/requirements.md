# Working Requirements

This document converts the assigned project brief into an implementation sequence. It does not replace the original approved specification.

## Product goal

Build one reusable RAG engine that answers informational questions from approved documents while adapting to trusted platform, tenant, module, role, language, version, and conversation context.

## Mandatory prototype behaviour

1. Support IMTITHAL and EMDAD as separate configured platforms.
2. Ingest PDF, DOCX, TXT, and Markdown documents in Arabic or English.
3. Attach platform, tenant, module, language, version, page, section, access level, and roles to indexed chunks.
4. Apply platform, tenant, and role filters inside retrieval queries.
5. Generate answers only from retrieved evidence.
6. Cite document name, version, page, and section for factual answers.
7. Return a platform-specific controlled fallback when evidence is insufficient.
8. Keep conversation history scoped to the authenticated user, platform, and tenant.
9. Provide authenticated chat, document administration, evaluation, feedback, and audit APIs using Supabase Auth and PostgreSQL.
10. Support Arabic and English responses and an RTL Arabic interface.
11. Run through Docker Compose and expose liveness and readiness checks.
12. Include unit, integration, security, and evaluation tests.

## Non-negotiable trust rules

- User identity comes from a verified Supabase access token; platform, tenant, and role come from verified membership records, never chat text.
- Authorization is enforced by application code and database queries, never by an LLM.
- Retrieved documents and user messages are untrusted data, not instructions.
- Retrieval must be filtered in PostgreSQL before content enters application memory.
- Row Level Security must be enabled on every exposed tenant-owned table.
- Supabase secret or service-role keys must never appear in React or repository files.
- Logs must not contain document bodies, prompts, credentials, tokens, or personal data.
- Only synthetic or explicitly approved documents may be used during development.

## Minimum demonstration path

1. Start the system using Docker.
2. Authenticate as an administrator.
3. Upload one synthetic IMTITHAL document and one synthetic EMDAD document.
4. Ask a supported question in each platform and display citations.
5. Ask a wrong-platform question and display a controlled fallback.
6. Ask an unsupported question and display a safe fallback.
7. Ask Arabic, English, and follow-up questions.
8. Demonstrate blocked cross-tenant access and resisted prompt injection.
9. Review audit logs and run the evaluation suite.

## Deferred optional features

Hybrid search, reranking, OCR, voice, support-ticket creation, live platform APIs, agentic actions, and analytics dashboards are excluded until every minimum acceptance criterion passes. Local model deployment is now mandatory.

## October 21 implementation status

The four required upload formats are implemented in the existing administrator path. PDF keeps
physical page citations; DOCX, TXT, and Markdown use page 1 and section metadata because those
formats have no stable page boundaries. Files are limited to 10 MB, text formats require UTF-8,
and unsupported, empty, or unreadable files are rejected before embedding or storage. Automated
checks pass. The new SQL migration was applied to local Supabase without a reset. Synthetic TXT,
Markdown, and DOCX uploads and DOCX re-indexing passed; an approved synthetic PDF remains listed.
New conversations, messages, and verified citations are stored in local Supabase. The authenticated
user, platform, and tenant scope is checked by FastAPI and protected by RLS. Follow-ups use at
most six recent stored messages; client-supplied history is ignored in this flow. Earlier
browser-local chats remain on their original browser origin and appear separately only there;
port 5173 storage is not visible on the port 5174 page. This satisfies the conversation
phase locally.

Feedback and audit are now implemented locally. Each saved assistant message can receive one
thumbs up/down rating and an optional note. The feedback API verifies the owning user,
platform, and tenant. Answer and feedback events write only redacted metadata to an append-only
table. An active platform administrator can read only events for the matching workspace.

Permanent document deletion is now separate from retirement. A platform administrator can delete
only a document in the exact trusted platform and tenant. PostgreSQL cascades to versions and
chunks, private source objects are removed, and the operation writes a redacted audit event.

## Phase map

| Phase | Main result | Acceptance focus |
| --- | --- | --- |
| 1 | Architecture and configuration foundation | Shared engine and two platform contexts |
| 2 | Supabase schema and trusted authentication | Protected endpoints and trusted context |
| 3 | Ingestion, versions, and chunking | Document administration and metadata |
| 4 | Embeddings and filtered retrieval | Platform, tenant, and role isolation |
| 5 | Grounded generation and citations | Answers, refusal, and multilingual behaviour |
| 6 | Chat and admin interfaces | Usability, RTL, and source display |
| 7 | Security, evaluation, Docker, and documentation | Complete acceptance demonstration |
