# Two-Week Local Implementation Plan

**Period:** September 7-20, 2026  
**Goal:** Replace the temporary keyword demo with the first real, fully local retrieval path.

This plan keeps each step small. A step is only marked complete after its focused checks pass.

## Week 1: Local AI and secure data foundation

| Step | Work | Review result | Status |
| --- | --- | --- | --- |
| 1 | Install and validate Ollama, `qwen3:8b`, and `qwen3-embedding:0.6b` | Local English, Arabic, and cross-language examples work without API keys | Complete |
| 2 | Add the small Ollama connection and local settings | Python can call either local model through one explainable class | Complete |
| 3 | Start local Supabase and create the first SQL migration | Platforms, tenants, roles, memberships, documents, versions, and chunks exist locally | Complete |
| 4 | Add trusted authentication and membership lookup | FastAPI gets platform, tenant, and role from trusted records rather than the question | Complete |
| 5 | Add basic access checks and focused tests | Wrong-platform and wrong-tenant access is blocked before retrieval | Complete |

## Week 2: Document ingestion and real retrieval

| Step | Work | Review result | Status |
| --- | --- | --- | --- |
| 6 | Create one synthetic document for each platform | Safe sample knowledge exists for IMTITHAL and EMDAD | Complete |
| 7 | Extract text and split it into small chunks with citation metadata | A live local upload stored 1 private PDF, 1 document, 1 version, and 3 page-aware chunks | Complete |
| 8 | Create local embeddings and save them in pgvector | A live upload stored 3 of 3 chunk vectors, each with 1,024 values | Complete |
| 9 | Search with platform and tenant filters first | English and Arabic questions retrieve authorized chunks; an EMDAD-only token returned 0 IMTITHAL rows | Complete |
| 10 | Connect retrieved evidence to the local answer model | Live English and Arabic answers used one precise citation; an injection-style question safely fell back | Complete |

## Not included in these two weeks

The administrator upload screen was started early so the ingestion flow can be reviewed visually.
It now stores the private source PDF and its database records. Conversation history, the full
evaluation suite, final Docker setup, and optional features remain outside this step.

## First measured local result

- `qwen3:8b` generated a grounded English answer and a grounded Arabic answer from synthetic evidence.
- Both models ran on the NVIDIA GPU.
- `qwen3-embedding:0.6b` produced 1,024-value vectors.
- In a small cross-language check, the correct English passage scored higher than an unrelated passage for an Arabic question, and the correct Arabic passage scored higher for an English question.

The complete first local RAG path is now proven. English and Arabic EMDAD questions produced
grounded answers from the supplier section, unrelated questions safely fell back, direct
cross-platform retrieval returned no rows, and an injection-style question did not override the
grounding rules.
