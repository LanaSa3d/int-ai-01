# INT-AI-01 Final Deliverables Manifest

**Date:** October 21, 2026  
**Commit:** `a1bc898`  
**Confidentiality:** Internal use; synthetic data only

| ID | Deliverable | Verified path/status |
| --- | --- | --- |
| D-001 | Requirements | `docs/requirements.md` |
| D-002 | Architecture | `docs/architecture.md` |
| D-003 | Source repository | `app/`, `frontend/`, `supabase/`, `tests/` |
| D-004 | Backend API | `app/`, Swagger at `/docs` |
| D-005 | Chat interface | `frontend/src/` |
| D-006 | Administration interface | React Knowledge Base |
| D-007 | Ingestion pipeline | `app/rag/document_extractor.py` |
| D-008 | Vector database | Supabase pgvector migrations |
| D-009 | Platform-aware retrieval | filtered vector-search SQL |
| D-010 | Tenant-aware retrieval | filtered SQL and isolation tests |
| D-011 | Authentication/authorization | `app/auth/`, memberships, RLS |
| D-012 | English/Arabic prompts | `app/ai/prompts.py` |
| D-013 | Docker | Dockerfiles, `compose.yaml`, final scripts |
| D-014 | IMTITHAL samples | `sample_data/documents/imtithal/` |
| D-015 | EMDAD samples | `sample_data/documents/emdad/` |
| D-016 | Tests | `tests/`; 69 passed |
| D-017 | Evaluation dataset | `evaluation/cases.json` |
| D-018 | Evaluation report | Markdown plus final DOCX/PDF |
| D-019 | Security report | Markdown plus final DOCX/PDF |
| D-020 | API documentation | `docs/api-guide.md` and Swagger |
| D-021 | Installation guide | Markdown plus combined DOCX/PDF |
| D-022 | Administrator guide | `docs/administrator-guide.md` |
| D-023 | User guide | `docs/user-guide.md` |
| D-024 | Technical report | Markdown plus final DOCX/PDF |
| D-025 | Presentation | final PPTX and PDF speaking guide |
| D-026 | Demonstration video | Externally blocked; complete recording script provided |
| D-027 | Source export | `INT-AI-01_Final_Source_2026-10-21.zip` |

The traceability matrix records all partial evidence. The ZIPs exclude credentials, local account
files, `.env` files, dependencies, models, caches, and local databases.

## December 4 report revision

- Final report: `output/pdf/INT-AI-01_Final_Report_2026-12-04.pdf`
- Presentation guide: `output/pdf/INT-AI-01_Combined_Report_Presentation_Guide_2026-12-04.pdf`
- Public benchmark evidence: `evaluation/public-benchmark-results-2026-12-04.json`

The benchmark evidence records a small local comparison (five cases per dataset) using the
project's chunker and local Qwen models in an isolated benchmark harness. It is not an
end-to-end authorization or production-scale evaluation and does not replace the platform tests.
