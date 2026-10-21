# Developer Guide

## Purpose

INT-AI-01 is one FastAPI service and one React application backed by local Supabase and Ollama.
Keep authorization in trusted Python and SQL code. Never move platform, tenant, role, or document
approval decisions into prompts or browser state.

## Main code areas

- `app/api/` contains authenticated HTTP endpoints.
- `app/auth/` verifies Supabase tokens and loads memberships.
- `app/rag/` extracts documents, chunks text, stores versions, and performs filtered retrieval.
- `app/ai/` calls local Ollama and builds grounded prompts.
- `app/conversations/` stores chats, feedback, and redacted audit events.
- `frontend/src/` contains the React chat and knowledge-base interface.
- `supabase/migrations/` is the authoritative database history.
- `evaluation/` and `tests/` contain repeatable acceptance evidence.

## Safe change process

1. Add a SQL migration instead of editing an applied migration.
2. Enforce identity and workspace scope before reading or writing tenant data.
3. Keep source documents and questions out of audit events and terminal output.
4. Add focused tests beside each behavior change.
5. Run Pytest, Ruff, mypy, the React build, and database lint before committing.

## Local checks

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy app
Push-Location frontend
npm run build
Pop-Location
npx supabase db lint
```

## Retrieval choices

Documents are split into 700-word chunks with 100-word overlap. Retrieval requests five nearest
authorized candidates. A result must meet the 0.45 similarity threshold, and FastAPI sends at
most three closely related chunks to the answer model. These are explainable prototype defaults;
change them only after a larger reviewed bilingual evaluation.

## Document lifecycle

Uploading creates an immutable version and private source object. Re-indexing builds replacement
chunks first and swaps them in one database transaction. Retiring preserves the record but removes
it from retrieval. Permanent deletion is a separate administrator action that removes the scoped
database record, dependent versions and chunks, and private storage objects.

## Environment and secrets

Use the tracked `.env.example` files as names-only templates. Real local values remain ignored.
The browser receives only the Supabase publishable key. The secret key stays in FastAPI.
