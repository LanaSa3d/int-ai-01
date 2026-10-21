# Administrator Guide

Sign in with a synthetic account that has the `platform_admin` role, then open **Knowledge base**.

## Upload

Choose the correct platform before uploading. Provide a title, version, language, optional module,
and access level. Accepted formats are PDF, DOCX, UTF-8 TXT, and UTF-8 Markdown, up to 10 MB.
PDF citations retain physical pages. Other formats use page 1 and preserve available section
headings. The server validates, extracts, chunks, embeds, privately stores, and records the file.

## Re-index, retire, and delete

Re-index downloads the original private file and atomically replaces its chunks and embeddings.
If processing fails, the old index remains intact. Retire changes approved versions to retired so
retrieval excludes them while history remains. Delete permanently removes the document, every
version and chunk, and its private source files after a confirmation. The server checks the exact
administrator platform and tenant scope and writes a redacted audit event. Replacing a document
means uploading a new version, never overwriting an old version.

## Audit

Administrators can use `GET /api/v1/platforms/{platform_id}/audit-events` in Swagger. The response
contains only actor ID, event type, result, conversation ID, duration, and time. Complete questions,
answers, prompts, document text, and credentials are deliberately excluded.
