# Weekly Progress Review - August 20, 2026

**Project:** INT-AI-01 - Platform-Aware RAG Chatbot for APTWatch Services  
**Intern:** Lana Saad  
**Internship period:** August 10 to October 10, 2026  
**Proposed project period:** August 10 to September 27, 2026 - pending supervisor confirmation  
**Current phase:** First small RAG flow

## One-minute progress summary

The project specification has been reviewed and reduced into an understandable implementation sequence. A small FastAPI foundation now loads separate IMTITHAL and EMDAD configurations and exposes health and readiness endpoints. The first temporary RAG flow also accepts a question, searches synthetic platform-specific passages, and returns either a citation or a safe fallback. Architecture, security boundaries, and the proposed technology stack are documented. Eight automated tests, Ruff, and mypy currently pass. No database, external AI provider, real APTWatch document, or confidential customer data has been connected.

## What is completed

- Reviewed the complete project specification and separated mandatory, recommended, and optional work.
- Chosen one shared configurable engine instead of separate chatbot codebases.
- Documented trusted context, SQL-first filtering, citation, refusal, and provider-independence principles.
- Created separate IMTITHAL and EMDAD YAML configurations.
- Created a FastAPI application factory.
- Added public liveness and development-readiness endpoints.
- Added the first chat request, answer, and citation models.
- Added simple platform-filtered retrieval over two synthetic passages.
- Added a temporary chat endpoint with cited answers and safe fallback behavior.
- Added tests for application startup, both platform configurations, namespace separation, and unknown-platform rejection.
- Added tests for supported IMTITHAL and EMDAD questions, wrong-platform questions, and unsupported questions.
- Configured Pytest, Ruff, and strict mypy checks.
- Added `.env.example`, `.gitignore`, and an internal-use notice.
- Prepared the project timeline and recorded the selected technology decisions.

## Evidence available in the project

| Evidence | Location or result |
| --- | --- |
| Working requirements | `docs/requirements.md` |
| Architecture and trust boundary | `docs/architecture.md` |
| Technology-stack decision | `docs/technology-stack.md` |
| Project timeline | `docs/project-timeline.md` |
| IMTITHAL configuration | `configs/platforms/imtithal.yaml` |
| EMDAD configuration | `configs/platforms/emdad.yaml` |
| Health API | `GET /api/v1/health` |
| Readiness API | `GET /api/v1/ready` |
| Temporary RAG API | `POST /api/v1/platforms/{platform_id}/chat/query` |
| Automated tests | 8 passed |
| Ruff | All checks passed |
| mypy | No issues in 12 source files |

## What is intentionally not implemented yet

- Supabase connection and SQL migrations.
- Authentication, membership loading, and Row Level Security.
- Document upload, parsing, chunking, and embeddings.
- Gemini embedding and pgvector retrieval.
- LLM calls, grounded answers, citations, and conversation history.
- React chat and administration interfaces.
- Docker and the final evaluation/security suites.

These features are scheduled as small weekly phases. The current keyword retrieval and copied synthetic answer are intentionally temporary and easy to inspect. Supabase and synthetic sample documents have been confirmed. Gemini embeddings and DeepSeek `deepseek-v4-flash` answer generation are selected for the later connected implementation.

## Suggested five-minute demonstration

1. Open `docs/architecture.md` and explain the trusted request flow.
2. Show the two files in `configs/platforms/` and explain how one engine changes by configuration.
3. Start the local API:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

4. Show these local endpoints:

   - `http://127.0.0.1:8000/api/v1/health`
   - `http://127.0.0.1:8000/api/v1/ready`

5. Open `http://127.0.0.1:8000/docs` and try the temporary RAG endpoint with:

   - an IMTITHAL control-owner question;
   - an EMDAD supplier question;
   - the supplier question under IMTITHAL to demonstrate the safe fallback.

6. Run the current checks:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   .\.venv\Scripts\python.exe -m ruff check .
   .\.venv\Scripts\python.exe -m mypy app
   ```

7. Show the timeline PDF, explain that RAG implementation has started in Week 2, and ask the supervisor to confirm the September 27 target.

## Expected API output

`GET /api/v1/health`

```json
{
  "status": "ok"
}
```

`GET /api/v1/ready`

```json
{
  "status": "ready",
  "configured_platforms": [
    "emdad",
    "imtithal"
  ]
}
```

The current readiness result means that the application and platform configurations loaded. It does not yet claim that a database or AI provider is connected.

## Choices confirmed after the meeting preparation

- The company-owned project may be stored in a private repository under Lana's personal GitHub account.
- A protected review deployment may later use `apt.alaasi.dev`.
- Only synthetic sample documents will be used during the prototype.
- Gemini `gemini-embedding-001` will create embeddings.
- DeepSeek `deepseek-v4-flash` will generate answers from retrieved evidence.

## Proposed goal for the next weekly review

After APTWatch reviews the first RAG flow, begin the Supabase security foundation:

- create the first platform, tenant, role, and membership tables;
- represent trusted user access separately from chat input;
- add the first Row Level Security rules;
- test allowed access and blocked cross-tenant access;
- keep the simple RAG flow working while the trusted context is connected.

Document ingestion and external AI services remain separate later steps.
