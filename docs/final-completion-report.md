# Final Completion Report

## Final state

INT-AI-01 runs one FastAPI RAG engine for separate IMTITHAL and EMDAD contexts. React, local
Supabase, PostgreSQL/pgvector, and local Ollama are packaged for a repeatable Windows demonstration.
It includes four-format ingestion, authorization-aware retrieval, grounded bilingual answers,
citations, fallback, conversations, feedback, audit metadata, document lifecycle controls,
evaluation evidence, tests, Docker, CI, and final documentation.

## Verification baseline

- Pytest: 69 passed; one third-party deprecation warning.
- Ruff: passed.
- mypy: passed for 34 source files.
- React production build: passed.
- Live evaluation: 9/9 selected cases passed; zero observed sensitive exposure.
- Latency: 2,356 ms mean, 470 ms median, 5,061 ms generated-answer average, 9,440 ms observed P95.
- Docker API and frontend: healthy in the latest recorded run.

## Acceptance status

The traceability matrix contains all 40 functional requirements, 25 non-functional requirements,
30 test cases, 27 deliverables, and 23 acceptance criteria. Partial statuses remain where full
evidence is absent. D-026 (final MP4), formal signatures, formal accessibility audit, sustained
concurrency, and selected bilingual/version/duplicate cases remain manual, partial, or external.

## Run and hand over

Run `scripts/start_final_demo.ps1`, open `http://127.0.0.1:5174`, and follow
`docs/final-demonstration-guide.md`. Local ignored credentials may prefill the browser without
entering Git or the archives. Hashes in `output/submission/SHA256SUMS.txt` verify package integrity.
