# Today's INT-AI-01 Presentation Guide

**Date:** October 21, 2026

## Use these exact files

1. PowerPoint: `output/presentation/INT-AI-01_Weekly_Progress_2026-10-21.pptx`
2. Speaking guide: `output/pdf/INT-AI-01_Weekly_Presentation_Guide_2026-10-21.pdf`
3. Evaluation report: `output/pdf/INT-AI-01_Evaluation_Report_2026-10-21.pdf`
4. Final completion report: `output/pdf/INT-AI-01_Final_Completion_Report_2026-10-21.pdf`
5. Quick evaluation explanation: `output/pdf/INT-AI-01_Evaluation_Explanation_2026-10-21.pdf`

Older August, September, and files containing `Complete`, `Detailed`, `Final`, `Ready`, or
`Updated` are archive material. Do not use them today.

## Presentation order

1. Introduce INT-AI-01 as one secure local RAG engine serving IMTITHAL and EMDAD.
2. Explain the problem: answers must use the correct platform, tenant, role, and approved document.
3. Show the architecture: React, FastAPI, Supabase/pgvector, and local Ollama.
4. Explain secure retrieval: authorization filters run before vector ranking.
5. Explain chunking: 700 words, 100-word overlap, Top K 5, threshold 0.45.
6. Show the Knowledge Base lifecycle: upload, list, re-index, retire, and permanent delete.
7. Show saved conversations, new chat, history deletion, feedback, and citations.
8. Present the evaluation statistics and security results.
9. Run the three live demonstrations below.
10. Close with limitations and final deliverables.

## Live demonstration

Open `http://127.0.0.1:5174`. The ignored local synthetic demonstration credentials remain
written and prefilled in the sign-in page so you can sign in directly. Do not show the local
credential file or include it in Git.

### Demo 1: IMTITHAL

Ask: `How do I assign a control owner?`

Show the grounded answer and the Synthetic IMTITHAL Controls Guide citation.

### Demo 2: EMDAD

Sign out, choose EMDAD, and ask: `How do I create a supplier?`

Show the grounded answer and the Synthetic EMDAD Supplier Guide citation.

### Demo 3: Wrong-platform protection

Return to IMTITHAL and ask: `How do I create a supplier?`

Show the controlled IMTITHAL fallback, empty citations, and no EMDAD supplier instructions.

## Evaluation numbers to say

The latest live evaluation passed 9 of 9 cases. Supported source retrieval and citation coverage
were both 100%. Fallback correctness was 100%. The three authorization and injection controls
passed. Mean latency was 2.356 seconds, median latency was 0.470 seconds, and observed P95 was
9.440 seconds because the first local model answer included cold startup. There were zero
confirmed sensitive-data exposures.

## Final message

The locally accepted prototype is complete and uses synthetic data only. It is not a production
deployment. OCR, public hosting, distributed rate limiting, and live APTWatch integrations remain
outside the approved project scope.
