# Test Report

**Date:** October 21, 2026

## Automated checks

- Pytest: 69 passed. One Starlette/FastAPI test-client deprecation warning came from a third-party
  dependency and was not a failure.
- Ruff: all checks passed.
- mypy: no issues in 34 checked Python source files.
- React production build: passed with Vite 8.3.4.
- npm audit: zero known vulnerabilities after dependency updates.
- Supabase database lint: no schema errors.
- Docker Compose configuration: valid.
- FastAPI and React Docker images: built successfully.

## Live checks

- Local Supabase migrations applied without resetting data.
- Docker API and frontend health checks reported healthy.
- Readiness listed `emdad` and `imtithal`.
- Live synthetic evaluation: 9 of 9 passed through the Docker API.
- Saved IMTITHAL feedback persisted after reopening its conversation.
- Administrator audit returned only approved metadata fields.
- IMTITHAL and EMDAD conversation histories remained isolated.
- Conversation deletion tests verified full user, platform, and tenant filtering before cascade.
- Document deletion tests verified administrator scope, relational cascade, private storage cleanup,
  and redacted audit recording.

## Coverage boundaries

Tests use synthetic content and local services. They do not establish production accuracy,
capacity, availability, regulatory compliance, or resistance to every possible adversarial input.

## Final artifact verification

- Seven final DOCX files were exported through installed Microsoft Word to PDF and inspected as
  page contact sheets. The packaged LibreOffice renderer could not run because LibreOffice is not
  installed; Word export was used as the documented equivalent rendering path.
- Matching final PDFs were generated from the same Markdown sources.
- The final presentation is the already rendered and reviewed October 21 deck under the final
  submission filename.
- The final ZIP is reopened, checked for excluded local files, and hashed during packaging.
