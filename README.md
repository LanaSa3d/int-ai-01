# INT-AI-01: Platform-Aware RAG Chatbot

Secure, multilingual, platform-aware Retrieval-Augmented Generation prototype for APTWatch services.

## Current status

The foundation is complete and the first small RAG flow is now working:

- project requirements have been reduced to a minimum viable acceptance scope;
- architecture and trust boundaries are documented;
- IMTITHAL and EMDAD are represented as separate platform configurations;
- the FastAPI application exposes liveness and readiness endpoints;
- the chat endpoint performs real pgvector search over authorized synthetic documents;
- supported questions return a citation and unsupported questions return a safe fallback;
- automated tests verify startup, configuration isolation, authentication, access control, local model calls, document extraction, chunking, embeddings, filtered vector retrieval, grounded generation, document administration, settings, citations, injection controls, and fallbacks;
- local Ollama runs the selected chat and embedding models without external AI APIs;
- local Supabase starts through Docker with the first protected database schema.
- FastAPI verifies local Supabase access tokens and loads trusted platform memberships.
- the chat endpoint blocks users who lack the requested platform or tenant membership.
- two short, clearly labelled synthetic PDF guides provide safe IMTITHAL and EMDAD test content.
- a first word-based chunking utility uses 700-word chunks with 100-word overlap while preserving page and section metadata;
- a minimal React interface supports sign-in, trusted membership display, questions, answers,
  citations, and controlled fallback messages;
- an administrator dashboard accepts PDF, DOCX, UTF-8 TXT, and UTF-8 Markdown files after checking the
  administrator role, stores each source file privately, and saves its version, chunks, and
  local embeddings;
- administrators can list stored versions, retire a document from retrieval, re-index its
  original private source file, and permanently delete a scoped document after confirmation.
- new chats, messages, and server-verified citations are stored in local Supabase and scoped to
  the authenticated user, platform, and tenant; the last six stored messages bound follow-ups.

The October 21 multi-format phase is implemented and passes automated checks. Its SQL migration
was applied to local Supabase without resetting data. Synthetic TXT, Markdown, and DOCX uploads
and DOCX re-indexing succeeded; the existing synthetic PDF remains approved and listed.
Earlier browser-only chats were not deleted or imported. They appear separately only when the
site is opened on the same browser origin that stored them. On this laptop, the old port 5173
browser storage does not appear on the new port 5174 page. New chats use database storage; the
browser cannot submit prior context or citations for them.

The conversation phase adds `POST/GET /api/v1/platforms/{platform_id}/conversations`,
`GET /api/v1/platforms/{platform_id}/conversations/{conversation_id}`, and
`POST /api/v1/platforms/{platform_id}/conversations/{conversation_id}/query`.
Every operation requires a verified token and exact platform/tenant membership. The answer API
loads at most six recent messages from that conversation, uses earlier questions only to clarify
follow-ups, and saves the question, answer, and retrieved citations in one transaction. The
older `/chat/query` endpoint remains available as a stateless compatibility path.

The feedback phase adds one thumbs up/down rating and an optional 500-character note to each
saved assistant message. The API checks the signed-in user's conversation scope before writing.
An administrator-only `GET /api/v1/platforms/{platform_id}/audit-events` endpoint returns the
latest 100 redacted metadata records. Audit writes contain IDs, event type, result, and duration,
not questions, answers, prompts, tokens, or document text.

The synthetic evaluation dataset in `evaluation/cases.json` covers bilingual retrieval,
cross-language answers, fallback, access denials, and direct injection. Run
`.venv\Scripts\python.exe -m scripts.run_evaluation` with the local services available. Detailed
results stay under ignored `tmp/`; the reviewed summary is in `docs/evaluation-report.md`.

Docker delivery is available in `compose.yaml`. It runs the production FastAPI and React builds,
while the existing Supabase CLI stack and Ollama models remain on the Windows host. Start Supabase,
then run `docker compose up --build -d`. See `docs/docker-delivery.md` for health checks,
persistent-data behavior, and shutdown commands.

Final handover guides are under `docs/`: setup, API, user, administrator, security controls,
evaluation, test report, known limitations, Docker delivery, demonstration checklist, architecture,
database design, timeline, and the final project summary.

Saved conversations can be permanently deleted from the chat sidebar. The API verifies the owner,
platform, and tenant together before PostgreSQL cascades to messages, citations, and feedback.

For this laptop, INT-AI-01 React is running at `http://127.0.0.1:5174` because port 5173 is
occupied by an unrelated application. FastAPI remains at `http://127.0.0.1:8000`.

The full first RAG path is now local: Ollama embeds the question, Supabase pgvector searches only
approved chunks authorized for the signed-in platform, tenant, and role, and `qwen3:8b` writes a
grounded Arabic or English answer from the strongest evidence. FastAPI attaches verified citations
and returns the platform fallback when retrieval or the model reports insufficient evidence.

## Technology direction

- Python 3.12
- FastAPI and Pydantic
- Local Supabase for PostgreSQL, authentication, storage, and pgvector
- SQL migrations tracked with the Supabase CLI
- Ollama with `qwen3-embedding:0.6b` for multilingual embeddings
- Ollama with `qwen3:8b` for grounded Arabic and English answers
- Supabase Auth JWTs with trusted platform and tenant membership records
- React for the minimal chat and administration interfaces
- Docker Compose for local deployment
- Pytest, Ruff, and mypy for quality checks

The implementation intentionally avoids coupling access control to prompts or to an LLM. Platform, tenant, and role restrictions will be enforced in FastAPI, approved database policies, and filtered PostgreSQL queries.

## Why Supabase

Supabase matches the intern's existing experience and keeps the prototype understandable:

- Supabase Auth handles sign-in and issues user access tokens.
- PostgreSQL stores users, platforms, tenants, documents, conversations, and audit records.
- pgvector stores document embeddings in the same database.
- Supabase Storage holds uploaded source files.
- Row Level Security provides a second protection layer around tenant-owned records.
- SQL migrations keep every database change visible and explainable.

React will use the local Supabase publishable key only for authentication. The Supabase secret key will remain on the FastAPI backend and will never be exposed in frontend code. Ollama runs locally and does not require an external AI API key.

Only synthetic IMTITHAL and EMDAD documents will be used. Real APTWatch or customer documents require separate approval.

The current sample PDFs are listed in [sample_data/README.md](sample_data/README.md). They
are fictional prototype inputs and are not official product documentation.

## Project planning and weekly review

- [Technology stack decision](docs/technology-stack.md)
- [Project timeline](docs/project-timeline.md)
- [Two-week local implementation plan](docs/two-week-implementation-plan.md)
- [Local database design](docs/database-design.md)
- [Presentation-ready timeline PDF](output/pdf/INT-AI-01_Project_Timeline.pdf)
- [August 21 weekly meeting guide](output/pdf/INT-AI-01_Weekly_Meeting_Guide_2026-08-21.pdf)
- [August 20 weekly progress review](docs/weekly-progress-2026-08-20.md)

## Planned phases

1. Requirements, architecture, and project foundation
2. First small RAG flow with synthetic passages and mock providers
3. Supabase schema, authentication, and access control
4. Document ingestion, chunking, embeddings, and filtered retrieval
5. Grounded generation, citations, and conversation controls
6. Chat and administration interfaces
7. Security, evaluation, and Docker delivery

See `docs/requirements.md` and `docs/architecture.md` for the working specification.

## Local setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the generated API documentation.

### Minimal React interface

The interface supports sign-in, trusted membership selection, English or Arabic questions,
answers, citations, controlled fallback messages, and an administrator document screen.
The document screen validates and extracts an uploaded PDF, DOCX, TXT, or Markdown file, creates its embeddings with the local
`qwen3-embedding:0.6b` model, stores the source file in a private Supabase Storage bucket, and
saves its document, version, citation-aware chunks, and vectors in PostgreSQL.

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

Copy `frontend/.env.example` to `frontend/.env.local` and replace the local Supabase publishable
key before starting it. The demonstration preparation script does this automatically.

For a review meeting, `scripts/prepare_weekly_demo.ps1` creates two temporary synthetic
administrator users: one with IMTITHAL-only membership and one with EMDAD-only membership.
It reuses valid synthetic demo accounts so stored chats remain accessible. Their credentials are
prefilled by a Git-ignored local file, not printed in the terminal or committed.

Open `http://127.0.0.1:5174` on this laptop. The preparation script uses 5173 only when it is
free or already serving this project.

The first RAG endpoint is:

```text
POST /api/v1/platforms/{platform_id}/chat/query
```

The protected access-context endpoint is:

```text
GET /api/v1/me/context
```

It requires `Authorization: Bearer <Supabase access token>` and returns the user's trusted
platform, tenant, and role memberships. The chatbot will use this context instead of trusting
tenant or role claims written inside a question.

The first administrator document endpoint is:

```text
POST /api/v1/platforms/{platform_id}/documents
```

It accepts one PDF, DOCX, UTF-8 TXT, or UTF-8 Markdown file plus its title, version, language,
module, access level, and tenant. The maximum upload size is 10 MB. FastAPI
verifies the signed-in user is a `platform_admin` for that exact platform and tenant before
storing the file or its chunks.

Example request body:

```json
{
  "question": "How do I assign a control owner?",
  "language": "en",
  "tenant_id": "22222222-2222-2222-2222-222222222222"
}
```

The chat request also requires `Authorization: Bearer <Supabase access token>`. The tenant ID
selects one of the user's tenants; it cannot create access because FastAPI verifies it against
the user's trusted membership before retrieval.

DOCX and text formats do not provide reliable physical page numbers. Their citations use page 1
and the nearest DOCX or Markdown heading as the section; plain TXT uses its filename as the
section. PDF keeps actual page numbers. The original file type is saved with each version.

For this local prototype, **Retire** is a reversible removal from retrieval. **Delete** permanently
removes a document, its versions and chunks, and its private source files after an administrator
confirmation. A replacement should be uploaded as a new version rather than overwrite an existing
version. Ollama currently runs on the Windows host. Redacted audit events are available through an
administrator-only API.

Run the checks with:

```powershell
pytest
ruff check .
mypy app
```

Start the local database services with:

```powershell
npx supabase start
```

Open the local Supabase dashboard at `http://127.0.0.1:54323`. Use `npx supabase stop`
when the local services are no longer needed.

## Confidentiality

Only synthetic, non-sensitive documents belong in `sample_data/`. Do not commit customer data, APTWatch confidential documents, credentials, API keys, or secrets.

This private internship repository is an internal work product and is not licensed for public
redistribution. See `docs/deliverables-register.md` for the final handover map.
