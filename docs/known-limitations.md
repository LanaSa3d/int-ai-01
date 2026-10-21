# Known Limitations

- The project is a local prototype using synthetic data, not a public or production deployment.
- The nine-case evaluation is too small for production threshold tuning. The Arabic IMTITHAL case
  passed 0.45 by a small margin.
- No OCR exists. Scanned PDFs without extractable text are unsupported.
- TXT and Markdown must use UTF-8. DOCX, TXT, and Markdown cite page 1 because they have no stable
  physical page boundaries.
- Retire excludes content from retrieval and keeps history. Permanent deletion is available to a
  scoped platform administrator and cannot be undone.
- Replace means uploading a new version. Existing versions are never overwritten.
- Ollama runs on the Windows host. Compose does not package model files.
- Supabase remains managed by the local Supabase CLI rather than the project Compose file.
- Audit events are available through the administrator API; the React interface focuses on chat
  and document lifecycle tasks.
- The prototype has no distributed rate limiter or production load certification.
- Earlier browser-only chats remain on their original browser origin and are not imported.
- Feedback comments are stored as supplied. The UI should be used only with synthetic notes.
- Local response times depend on laptop CPU, memory, and model warm-up.
