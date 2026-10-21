# INT-AI-01 Project Timeline

**Proposed project period:** August 10 to September 27, 2026

**Internship period:** August 10 to October 10, 2026

**Review cadence:** Weekly

**Development approach:** Build a small working path early, then improve and secure it each week.

**Current update (October 21, 2026):** The dates below are the original proposed schedule, not
a claim that every listed feature is finished. The local RAG path, PDF administration, and React
interface exist. Multi-format ingestion is implemented, automated checks pass, and the new
Supabase migration and synthetic uploads were verified locally. Database-backed conversations,
messages, citations, bounded follow-ups, and RLS isolation are now verified locally too. Earlier
browser-only chats remain separate. Feedback and redacted, append-only audit events are now
implemented and locally verified. The bilingual evaluation and security suite passed all nine
live cases and deterministic injection/citation tests. Dockerfiles, Compose, health checks, and
host Ollama/Supabase instructions are complete. Setup, API, user, administrator, security, test,
limitations, demonstration, and final-summary guides now complete the local handover.

This is a seven-week project plan, not an internship-long plan. It starts the RAG implementation in Week 2 so APTWatch can review working logic early instead of waiting until the final weeks.

## Timeline overview

```mermaid
gantt
    title INT-AI-01 Platform-Aware RAG Chatbot
    dateFormat YYYY-MM-DD
    axisFormat %b %d

    section Foundation
    Requirements and FastAPI foundation       :done, w1, 2026-08-10, 7d

    section Early working path
    First RAG logic and synthetic demo         :done, w2, 2026-08-17, 7d

    section Secure implementation
    Supabase data and access control            :w3, 2026-08-24, 7d
    Ingestion, chunking, and retrieval           :w4, 2026-08-31, 7d
    Grounded generation and conversation         :w5, 2026-09-07, 7d

    section Product and delivery
    React chat and administration                :w6, 2026-09-14, 7d
    Security, evaluation, Docker, and handover   :w7, 2026-09-21, 7d
```

## Weekly implementation and review plan

| Week | Dates | What will be built | What APTWatch can review | Status |
| --- | --- | --- | --- | --- |
| 1 | Aug 10-16 | Requirements, architecture, platform configuration, FastAPI foundation, health endpoints, and initial tests | Project structure, architecture, separate IMTITHAL/EMDAD configurations, and test results | Complete |
| 2 | Aug 17-23 | First small RAG flow: request/response models, query orchestrator, simple synthetic retrieval, citations, fallback, and tests | A question enters the API, finds a synthetic platform-specific passage, and returns a cited answer or safe fallback | Complete |
| 3 | Aug 24-30 | Supabase schema, Auth context, platforms, tenants, roles, memberships, Row Level Security, and access tests | A user can access an allowed tenant while cross-tenant and wrong-platform access are blocked | Complete |
| 4 | Aug 31-Sep 6 | Document upload, versioning, parsing, chunking, metadata, local Ollama embeddings, pgvector, and filtered retrieval | Synthetic IMTITHAL and EMDAD documents are uploaded and searched without platform or tenant mixing | PDF path complete; other formats await live verification |
| 5 | Sep 7-13 | Local Ollama grounded generation, Arabic/English prompts, evidence threshold, citations, refusal, bounded follow-ups, and prompt-injection tests | Supported questions return cited answers; unsupported and wrong-platform questions safely refuse | Core path complete; follow-up storage partial |
| 6 | Sep 14-20 | Minimum React chat and administration pages, login, Arabic RTL layout, English layout, citations, upload, delete, and re-index | Reviewers use the browser interface for the required chat and document-management paths | Interface and retire/re-index present; permanent deletion undecided |
| 7 | Sep 21-27 | Evaluation suite, security tests, redacted audit logs, Docker, final documentation, fixes, and protected review deployment | Complete acceptance demonstration and handover package | Remaining |

## When the RAG logic is implemented

| RAG part | Start | Final connection |
| --- | --- | --- |
| Request and response models | Week 2 | Refined through Week 5 |
| Query-flow orchestration | Week 2 | Connected to authenticated context in Week 3 |
| Retrieval logic | Simple synthetic retrieval in Week 2 | Local Ollama embeddings and filtered pgvector retrieval |
| Platform-specific citations and fallback | Week 2 | Evidence thresholds and final citation validation in Week 5 |
| Authentication and authorization | Week 3 | Re-tested during Week 7 security testing |
| Document ingestion and chunking | Week 4 | Re-index and deletion available through the Week 6 administration page |
| Arabic and English answer generation | Week 5 | Displayed in the Week 6 React interface |
| Conversation context and prompt-injection controls | Week 5 | Included in Week 7 evaluation and security tests |

## Why this order is useful

Week 2 produces a thin end-to-end RAG example using synthetic text and deterministic mock providers. It is intentionally simple, but it makes the query flow visible and testable early. Later weeks replace each simple part with the required secure implementation without redesigning the whole application.

This means the team can review the RAG behavior throughout development while security, database filtering, multilingual retrieval, and the interface are added in controlled steps.

## Scope protection

- Only synthetic IMTITHAL and EMDAD documents are used during development.
- Local Ollama embeddings and answers remain behind a small replaceable class.
- Automated tests use mock responses so they run quickly without loading the local models.
- Optional OCR, voice, reranking, hybrid search, support tickets, live platform APIs, and agentic actions remain deferred.
- September 28 to October 10 remains available for feedback or requested corrections rather than planned core development.
