# Final Demonstration Guide

## Start

Run `powershell -ExecutionPolicy Bypass -File .\scripts\start_final_demo.ps1`. Keep the React
interface at `http://127.0.0.1:5174`, Swagger at `http://127.0.0.1:8000/docs`, and Supabase Studio
at `http://127.0.0.1:54323` ready. The ignored local demonstration account file pre-fills the
sign-in form; it is never committed or included in exports.

## Demonstration order

1. Show Docker health, then sign in to IMTITHAL.
2. Show the approved synthetic IMTITHAL document in Knowledge Base.
3. Ask: `How do I assign a control owner?` Open the citation and point to document, version, page,
   and section.
4. Start a new chat, ask a follow-up, then show saved history and deletion.
5. Ask the wrong-platform supplier question. Confirm fallback and no EMDAD citation.
6. Sign out, choose EMDAD, and ask: `How do I create a supplier?` Open its EMDAD citation.
7. Demonstrate an unsupported question and a direct prompt-injection attempt.
8. Show one Arabic/cross-language query and correct direction/layout.
9. As administrator, show upload formats, re-index, retire, permanent deletion wording, feedback,
   audit metadata, and evaluation results. Do not delete the prepared demo documents.
10. Show Swagger, the filtered SQL migration, and the test/evaluation reports.

## Recording checklist

Record the same order for D-026. Hide notifications and unrelated windows. Never show `.env`,
tokens, Supabase keys, terminal history containing secrets, or real customer information. The
required MP4 remains a manual deliverable because an accurate presentation recording requires
Lana's narration and final approval.

## Backup

If local generation is slow, show the recorded evaluation report and citation screenshots, then
use Swagger health/readiness to prove service status. Explain that Ollama is local and response
time depends on laptop hardware.
