# Final Project Summary

INT-AI-01 is a local platform-aware RAG prototype for APTWatch services. It supports separate
IMTITHAL and EMDAD workspaces, trusted Supabase authentication and membership checks, authorized
pgvector retrieval, local Qwen embeddings and answers, Arabic and English, verified citations,
controlled fallback, saved conversations, feedback, and redacted audit metadata.

Administrators can upload PDF, DOCX, TXT, and Markdown synthetic documents, list versions,
re-index the original source, retire content from retrieval, and permanently delete a document
with scoped authorization and audit metadata. The chunker uses 700 words with
100-word overlap. Retrieval requests up to five authorized candidates, then applies a 0.45 minimum
similarity and a small evidence margin before sending at most three chunks to Qwen.

The final local delivery uses SQL migrations, Pytest, Ruff, mypy, a React production build, Docker
health checks, and a nine-case bilingual security evaluation. FastAPI and React run through Docker
Compose; Supabase and Ollama remain on the Windows host. All repository content and demonstrations
use synthetic information.

The prototype intentionally excludes OCR, live APTWatch APIs, support-ticket actions, voice,
hybrid search, reranking, public deployment, and production analytics. The next responsible step
would be a larger reviewed bilingual evaluation set before changing retrieval thresholds or
considering deployment.
