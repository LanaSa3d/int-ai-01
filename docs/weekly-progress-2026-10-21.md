# Weekly Progress - October 21, 2026

**Project:** INT-AI-01 Platform-Aware RAG Chatbot for APTWatch Services
**Prepared by:** Lana Saad
**Focused phases:** Multi-format ingestion, then scoped conversations

## What was completed

The existing PDF upload and re-index path now dispatches by file type. Administrators can submit
PDF, DOCX, UTF-8 TXT, and UTF-8 Markdown through the same interface. DOCX paragraphs and tables,
Markdown headings, and UTF-8 Arabic or English text become citation-aware chunks. The browser
accepts the four formats and shows each saved version's type. The Storage bucket and SQL save
function have a new migration. Automated tests pass. The migration applied to local Supabase
without resetting data; synthetic TXT, Markdown, and DOCX uploads succeeded, the existing PDF
remains listed, and DOCX re-indexing succeeded.

## How it works

FastAPI first verifies that the signed-in user is an administrator for the selected platform and
tenant. It rejects unknown extensions, empty files, files over 10 MB, invalid DOCX, and non-UTF-8
text. It extracts readable sections, splits them into the existing 700-word chunks with 100-word
overlap, asks local Ollama for 1,024-value embeddings, and saves the private source plus metadata
and chunks. The existing filtered pgvector search remains unchanged.

PDF has real page numbers. DOCX, TXT, and Markdown use page 1 because those formats do not have
stable physical pages; DOCX/Markdown headings identify sections, and TXT uses its filename.

## Important files and code

- `app/rag/document_extractor.py`: maps extension to file type and extracts sections.
- `app/api/documents.py`: validates upload and re-indexes by format after role checks.
- `app/rag/document_store.py`: sends the correct Storage MIME type and SQL `p_file_type`.
- `supabase/migrations/20261021090000_multiformat_documents.sql`: updates the private bucket
  and transactional save function; it does not alter existing rows.
- `frontend/src/App.jsx`: file picker and version-list format labels.

## Database and API changes

The `document_versions.file_type` column already existed; the migration makes the ingestion RPC
store its actual value instead of always writing `pdf`. The private Storage bucket now permits the
four MIME types. The existing `POST /api/v1/platforms/{platform_id}/documents` endpoint accepts
the four formats and includes `file_type` in its response. The list endpoint also returns
`file_type`. No new endpoint is needed.

## Security rules

Authorization still happens before reading or storing content. Storage is private; the Supabase
secret remains server-side. Content is not sent to the model until platform, tenant, role, module,
and approval filters run in the database. Only synthetic documents belong in this prototype.
Unknown or malformed formats are rejected without storage.

## Tests performed

- `pytest`: 54 passed, one third-party Starlette warning; no test failure.
- `ruff check .`: all checks passed.
- `mypy app`: no issues in 27 source files.
- `npm run build`: passed.
- Local migration: applied without resetting data.
- Live uploads: synthetic TXT, Markdown, and DOCX returned HTTP 200 with one chunk each; the
  approved synthetic PDF remained listed. DOCX re-indexing succeeded.
- Local service checks: FastAPI health/readiness, Swagger, Supabase Studio, React, and Ollama
  responded. IMTITHAL, EMDAD, and Arabic questions answered with citations; wrong-platform and
  unsupported questions returned controlled fallbacks with no citations.

## Demonstration steps

1. Start Docker Desktop, Supabase, FastAPI, Ollama, and React.
2. Sign in to IMTITHAL as a synthetic administrator and open Knowledge Base.
3. Upload a synthetic DOCX, TXT, or Markdown file; point out the title, language, module, access,
   file type, page/section citation fields, and chunk count.
4. Re-index that version and confirm its chunks remain searchable.
5. Ask an IMTITHAL question and show a citation. Switch to the EMDAD account and verify its own
   synthetic answer; an EMDAD question under IMTITHAL should safely fall back.

## Known limitations and decisions

- The new-format upload checks were synthetic and local; no production deployment was tested.
- DOCX, TXT, and Markdown citations use page 1 by convention, not physical pagination.
- Earlier browser-local chats remain on their original browser origin and are not silently
  imported into verified database history. Port 5173 storage is not visible at port 5174.
- Retire removes a document from retrieval but does not permanently delete it.
- Replace should create a new version; overwriting an existing version is not implemented.
- Ollama runs on the Windows host for now. The final Docker placement is undecided.
- Audit logs are not implemented; an administrator-only API is the temporary first choice.

## Conversation phase completed later today

New chats are stored in local Supabase. The React sidebar lists them after sign-in, reopens all
their messages after reload, and shows earlier browser-only chats under a separate heading when
the page is opened on the same browser origin that stored them.
FastAPI loads at most the last six messages for a follow-up. The answer still uses the existing
authorized retrieval and grounded local Qwen path. A SQL function saves the new question,
assistant answer or fallback, and citations from retrieved chunks in one transaction.

### Important files and code

- `supabase/migrations/20261021100000_conversations.sql`: conversations, messages, citations,
  read-only user RLS, and atomic service-role save function.
- `supabase/migrations/20261021101000_message_order.sql`: stable message sequence; transaction
  timestamps alone did not preserve question-before-answer order.
- `app/conversations/store.py`: every lookup filters by user, platform, and tenant.
- `app/api/conversations.py`: authenticated create, list, load, and query endpoints.
- `frontend/src/App.jsx`: database-backed chat list, new chat, reopen, and preserved local history.
- `scripts/prepare_weekly_demo.ps1`: reuses valid demo accounts, identifies the right frontend,
  and uses port 5174 when another app owns 5173 without printing temporary passwords.

### Database, API, and security

The three new tables have RLS. An active membership in the exact platform and tenant is needed
for direct user reads. Browser users have no insert/update/delete policy; only FastAPI writes
using its server-side credential after verifying membership. The save function also checks the
conversation owner and scope. The browser cannot choose a different conversation's history or
submit its own citations. The old stateless chat endpoint remains for compatibility.

Endpoints added:

- `POST /api/v1/platforms/{platform_id}/conversations`
- `GET /api/v1/platforms/{platform_id}/conversations`
- `GET /api/v1/platforms/{platform_id}/conversations/{conversation_id}`
- `POST /api/v1/platforms/{platform_id}/conversations/{conversation_id}/query`

### Tests and demonstration

- `pytest`: 60 passed; one third-party Starlette testing warning, not a failure.
- `ruff check .`: all checks passed.
- `mypy app`: no issues in 31 source files.
- `npm run build`: passed.
- Both SQL migrations applied locally without resetting data. A real IMTITHAL conversation
  saved a cited answer and a follow-up; a separate unsupported question saved a fallback.
- Direct Supabase reads showed IMTITHAL and EMDAD accounts seeing only their own conversations,
  messages, and citations. A cross-platform API request returned 403.
- The React interface reopened IMTITHAL history after reload. EMDAD started with no IMTITHAL
  chats and saved its own supplier answer with an EMDAD citation.

For a live demonstration, open `http://127.0.0.1:5174`. Port 5173 is used by another local app.
Sign in to IMTITHAL, ask about a control owner, ask a follow-up in the same chat, make a new chat,
and reopen the old one. Then sign out, choose EMDAD, and ask about a supplier. Do not show any
demo passwords or backend keys on the projected screen.

### Limitations and next step

This is local prototype storage, not a production deployment. Earlier browser-only chats are
not imported as verified records. Feedback and audit were the next phase and are documented
below. Retire remains a recoverable retrieval exclusion; replacement remains a
new version; Ollama remains on the Windows host; an administrator-only audit API is the simplest
temporary audit-view choice.

## Feedback and audit phase completed later today

The existing saved-conversation API now accepts thumbs up/down and an optional short note for
each assistant message. FastAPI confirms the message belongs to the authenticated user's exact
platform and tenant before the server writes it. `feedback` keeps one changeable rating per
assistant message. `audit_events` records answer and feedback event metadata only; a database
trigger rejects update or delete. Only active platform administrators can list the latest 100
events for their workspace through the API. There is no audit screen yet.

Important files: `supabase/migrations/20261021110000_feedback_audit.sql`,
`app/api/activity.py`, `app/conversations/activity.py`, `app/api/conversations.py`, and
`frontend/src/App.jsx`. The answer path records `answered` or `fallback` with elapsed time;
the feedback path records `recorded`. The event payload never contains questions, prompts,
tokens, document text, or generated answers.

The SQL migration applied locally without resetting data. A live IMTITHAL Qwen answer returned
two citations, a thumbs-up rating persisted after reopening the chat, and the admin audit API
returned two events with only permitted metadata fields. Focused integration and unit tests
cover access checks and redaction. Full project check results are recorded in the final test
report after the remaining phases. The next phase is bilingual evaluation and security testing.

## Evaluation and security phase completed

`evaluation/cases.json` contains nine synthetic cases: supported IMTITHAL and EMDAD questions,
Arabic cross-language questions, wrong-platform and unsupported questions, direct injection,
unauthorized platform, and cross-tenant access. The local runner records the retrieved document,
top similarity, citation validity, fallback, language check, HTTP status, and response time. It
does not save credentials, prompts, answer text, or retrieved chunks in the report.

All nine live cases passed. English similarities were 0.8743 and 0.8497. Arabic cross-language
similarities were 0.4878 and 0.6546. The wrong-platform and unsupported results fell below the
0.45 threshold and returned empty-citation fallbacks. Unauthorized platform and tenant requests
returned 403 before retrieval. Deterministic tests cover indirect injection and prove that the
application builds citations from retrieval metadata rather than model text. See
`docs/evaluation-report.md` for the full table and limitations. Docker delivery is next.

## Docker delivery completed

`compose.yaml` builds FastAPI from the root `Dockerfile` and React from
`frontend/Dockerfile`. Both images have health checks. Local Supabase stays under the Supabase CLI
so its existing Auth, Storage, migrations, and persistent volumes remain intact. Ollama stays on
Windows so its two downloaded models are reused. The API container reaches both through
`host.docker.internal`. Secrets come from the ignored `.env`; no tracked Compose value or image
contains the backend key. Startup, shutdown, restart, health, and persistence instructions are in
`docs/docker-delivery.md`. Final documentation and presentation are next.

## Final handover documentation completed

The handover now includes focused setup, API, user, administrator, security, Docker, evaluation,
test, limitation, demonstration, and final-summary guides. The lifecycle decisions remain
explicit: retire preserves history, delete is permanent, replace creates a new version,
Ollama stays on Windows, and audit events are available to administrators through the API. The final presentation package
summarizes the finished project and provides a natural live-demo script and backup plan.

## Acceptance and evaluation gap closure

Saved chats now have a confirmed delete action. FastAPI matches the authenticated owner, platform,
and tenant before deleting; PostgreSQL cascades to messages, citations, and feedback, while a
redacted audit event remains. The benchmark records now follow the project specification fields,
and the evaluation report maps all 30 required test cases and all 23 acceptance criteria. The
automated suite now contains 69 passing tests after adding scoped conversation and document
deletion coverage.

## Final completion update

The approved brief was reviewed as a 27-deliverable checklist. Permanent document deletion is now
a separate administrator action while retirement remains available for recoverable removal from
retrieval. Deletion verifies platform and tenant scope, removes the database record and dependent
chunks, cleans up private source objects, and writes a redacted audit event.

The handover now includes a developer guide, technical report, security test report, future
development recommendations, and a deliverables register. The register identifies the live
demonstration recording as external evidence because the presentation was already delivered.
