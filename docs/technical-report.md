# INT-AI-01 Final Technical Report

**Platform-Aware RAG Chatbot for APTWatch Services**  
Prepared by Lana Saad | Supervisor: Dr. Almuthanna Alageel  
Software Engineering Internship Project | October 21, 2026  
Confidential - Internal Use

## Document control

Version 1.0 records the final verified prototype. The repository is private and contains synthetic
data only. Formal acceptance is subject to supervisor and technical-reviewer sign-off.

## Executive summary

INT-AI-01 is a local retrieval-augmented generation prototype serving IMTITHAL and EMDAD from one
shared FastAPI engine. It retrieves approved evidence from PostgreSQL/pgvector, asks local Qwen to
answer from that evidence, adds verifiable citations, and returns a controlled fallback when the
evidence is weak. React provides sign-in, saved conversations, feedback, citations, and an
administrator Knowledge Base. Local Supabase provides authentication, storage, PostgreSQL, RLS,
and pgvector; Ollama keeps generation and embeddings on the laptop.

## Problem, objectives, and scope

The project addresses a support problem: guidance exists in documents, but users need a quick
answer that respects the platform, tenant, and role they are allowed to use. The objective is an
explainable prototype, not an autonomous agent. Mandatory scope includes secure ingestion,
filtered retrieval, bilingual grounded answers, citations, history, administration, evaluation,
tests, and Docker delivery. OCR, hybrid retrieval, reranking, public hosting, and live customer
integrations remain optional and excluded.

## Technology stack

React and JavaScript keep the interface direct. FastAPI and Pydantic provide typed APIs.
Supabase combines Auth, Storage, PostgreSQL, RLS, and pgvector. Ollama runs `qwen3:8b` for answers
and `qwen3-embedding:0.6b` for 1,024-value embeddings. Pytest, Ruff, mypy, Vite, Docker, and GitHub
Actions provide repeatable verification. Application-owned provider protocols keep the RAG code
separate from concrete model and repository implementations.

## Architecture and trust boundaries

The browser is untrusted and receives only public Supabase configuration plus user-facing data.
Supabase verifies the access token. FastAPI loads active membership records and builds trusted
platform, tenant, role, module, and language context. PostgreSQL applies authorization filters
before vector ranking. Ollama receives only filtered evidence. The Supabase backend secret never
enters React.

Query flow: authenticate, load membership, embed the question, filter and rank approved chunks,
apply Top K and threshold, generate from evidence, validate citations/fallback, save bounded
conversation data, and write a redacted audit event.

Ingestion flow: validate file/metadata, extract text, reject empty/no-text content, normalize,
create page- or section-aware chunks, embed locally, and replace database chunks transactionally.

## Data design and authorization

The database separates platforms, tenants, memberships, documents, immutable document versions,
chunks, conversations, messages, citations, feedback, and append-only audit events. Private source
files live in Supabase Storage. RLS protects tenant-owned rows. Permanent deletion removes source
and dependent vectors; retirement keeps history but removes a version from retrieval.

All business endpoints require authentication and appropriate membership. Administrator actions
also require an allowed role. Platform, tenant, and role come from trusted membership records,
not question text. The filtered pgvector SQL checks approved status, platform, tenant/shared scope,
role, optional module, and version before similarity ordering.

## Ingestion, retrieval, and generation

The administrator can upload PDF, DOCX, TXT, and Markdown files up to the configured limit. PDF
keeps physical pages. DOCX and Markdown preserve heading sections; TXT uses a stable section.
Chunks inherit platform, tenant, module, document, version, page, section, language, access level,
roles, approval/current/index status, and content hash. Corrupt, empty, unsupported, duplicate,
and no-text cases have safe handling. A second structure-aware comparison remains partial.

Text is split at 700 words with 100-word overlap. Vector search requests up to five authorized
candidates (`Top K = 5`). A minimum similarity of 0.45 rejects weak matches. These are prototype
defaults, not universal constants; they should be re-tuned with a larger benchmark.

The Qwen prompt treats questions and documents as untrusted data and allows only approved evidence.
Factual answers receive citations built from retrieval records. Missing evidence, unsupported
source identifiers, empty generation, or invalid citations produce a platform-specific fallback.

## Conversations, administration, feedback, and audit

Conversations are scoped to authenticated user, platform, and tenant. Follow-ups use no more than
the last six messages. Users can start and permanently delete chats. Administrators can upload,
list, re-index, retire, and permanently delete documents. Feedback stores a rating and optional
short comment. Audit events contain safe identifiers, result, timing, and reason codes, not
complete questions, prompts, chunks, answers, passwords, tokens, or keys.

## Languages, APIs, and deployment

Platform configuration provides bilingual fallback and terminology. The interface changes text
direction for Arabic. Multilingual embeddings support cross-language retrieval, while the answer
language follows the request. Live evidence includes an Arabic question using English evidence;
the wider Arabic-source and language-change matrix remains partially verified.

Swagger documents health/readiness, chat, conversations, feedback, document lifecycle, audit, and
evaluation routes. Docker Compose builds FastAPI and React. Supabase remains CLI-managed and
Ollama runs on the Windows host through `host.docker.internal`. The final PowerShell scripts start
and stop the complete local demonstration.

## Testing, evaluation, performance, and accessibility

The final recorded automated run contains 69 passing tests, one harmless third-party Starlette
deprecation warning, no Ruff findings, no mypy issues in 34 source files, and a passing Vite build.
The selected live evaluation passed 9/9 cases with zero observed sensitive-data exposure. Mean
latency was 2,356 ms, median 470 ms, generated-answer average 5,061 ms, and observed P95 9,440 ms.
These figures describe the recorded sample, not a production service-level commitment.

Security evidence covers unauthenticated access, tenant/platform/role isolation, prompt injection,
safe fallback, deletion, history scoping, audit redaction, and frontend-secret absence. The
interface uses labels, keyboard-operable native controls, visible focus, loading/error messages,
responsive layout, and RTL behavior. This was a manual walkthrough; formal WCAG and sustained
concurrency testing remain future work.

## Deliverables, limitations, and conclusion

The deliverables register maps D-001 through D-027. All repository/document deliverables are
available except D-026, the final demonstration MP4, which requires manual recording and approval.
Acceptance criterion 23 is therefore partial, and criterion 13 has bounded bilingual evidence.
Supervisor and technical-reviewer signatures are external. The prototype does not establish
production capacity, regulatory compliance, or comprehensive adversarial resistance.

The project demonstrates the core engineering claim: one RAG engine can serve two configured
platforms while enforcing trusted platform, tenant, role, and document controls before retrieval
results reach a local model.

## Appendices

- `docs/requirements-traceability-matrix.md`
- `docs/api-guide.md`
- `docs/test-report.md` and `docs/security-test-report.md`
- `docs/evaluation-report.md`
- `docs/final-demonstration-guide.md`
- `docs/installation-guide.md` and `docs/developer-guide.md`
