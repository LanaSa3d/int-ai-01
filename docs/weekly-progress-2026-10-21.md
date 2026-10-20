# Weekly Progress - October 21, 2026

**Project:** INT-AI-01 Platform-Aware RAG Chatbot for APTWatch Services
**Prepared by:** Lana Saad
**Focused phase:** PDF, DOCX, TXT, and Markdown ingestion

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
- Browser-local chat history and bounded follow-ups are present but not yet persisted in scoped
  conversation tables. They are preserved for Phase 2.
- Retire removes a document from retrieval but does not permanently delete it.
- Replace should create a new version; overwriting an existing version is not implemented.
- Ollama runs on the Windows host for now. The final Docker placement is undecided.
- Audit logs are not implemented; an administrator-only API is the temporary first choice.

## Next steps

Begin Phase 2: user-, platform-, and tenant-scoped database conversations and citations.
