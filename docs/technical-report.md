# Technical Report

## System summary

INT-AI-01 is a local platform-aware retrieval-augmented generation prototype for IMTITHAL and
EMDAD. One shared FastAPI engine serves both platforms while configuration and trusted membership
records select branding, fallback text, document scope, and access. React provides sign-in, saved
chat history, citations, feedback, and administrator document management.

## End-to-end flow

1. Supabase Auth verifies the user and FastAPI loads active platform, tenant, and role memberships.
2. Ollama embeds the question locally with `qwen3-embedding:0.6b`.
3. PostgreSQL filters approved records by platform, tenant, role, and optional module before
   pgvector ranks similarity.
4. FastAPI applies the 0.45 threshold and limits evidence to closely related chunks.
5. `qwen3:8b` receives a strict grounding prompt, the question, and only authorized evidence.
6. FastAPI attaches citation metadata from retrieval records and saves the exchange when the
   request belongs to a conversation.

## Data design

The schema separates platforms, tenants, memberships, documents, immutable versions, chunks,
conversations, messages, citations, feedback, and append-only audit events. Tenant-owned tables
use Row Level Security. Source files live in a private Supabase Storage bucket. Cascading foreign
keys keep dependent data consistent when an authorized permanent deletion occurs.

## Ingestion

The administrator can upload PDF, DOCX, TXT, and Markdown files up to 10 MB. PDF keeps physical
page numbers. DOCX and Markdown preserve heading-based sections; TXT uses its filename as the
section. Non-paginated formats cite page 1. The chunker uses 700 words and 100-word overlap so
steps near a boundary remain available in the next chunk.

## Conversation and feedback

Saved conversations belong to one authenticated user, platform, and tenant. Follow-ups use at
most the last six messages, which keeps context useful and bounded. Users can start or delete
chats and rate saved answers. Verified citations are stored with assistant messages.

## Deployment

Docker Compose runs production FastAPI and React images. Local Supabase remains managed by the
Supabase CLI, and Ollama runs on the Windows host so model files are not duplicated inside the
Compose project. Health checks cover the API and frontend. Setup and shutdown commands are in
`docs/setup-guide.md` and `docs/docker-delivery.md`.

## Verification result

The project includes unit, integration, security, and live evaluation checks. The latest recorded
run passed the Python suite, Ruff, mypy, the React production build, database lint, Docker health
checks, and the nine-case live bilingual evaluation. Exact current counts belong in
`docs/test-report.md` after each final run.
