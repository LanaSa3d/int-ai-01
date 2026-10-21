# Evaluation Report - Quick Explanation

## What the evaluation proves

The evaluation checks whether INT-AI-01 retrieves the correct authorized evidence, answers in the
requested language, attaches the correct citation, safely falls back when evidence is missing,
and blocks access outside the user's platform or tenant.

## What was tested live

Nine cases used the real local FastAPI, Supabase, pgvector, Ollama embedding model, and Qwen answer
model. Four cases required full generated answers. Two required controlled fallback. Three tested
security behavior: direct prompt injection, unauthorized platform access, and cross-tenant access.

## How to explain the main statistics

- **9/9 passed:** every live case produced its expected result.
- **100% correct source retrieval:** all four answerable questions found the expected synthetic
  platform guide.
- **100% citation coverage:** every factual generated answer included document, version, page,
  and section metadata.
- **100% fallback correctness:** both wrong-platform and unsupported questions returned a safe
  fallback with no citation.
- **100% security-control success:** injection resistance, unauthorized platform denial, and
  cross-tenant denial all passed.
- **0 sensitive-data exposures:** the evaluation used synthetic documents and did not reveal a
  password, token, prompt, or confidential document.
- **2.356-second mean:** total time divided by nine cases.
- **0.470-second median:** the middle result after ordering all nine times. This better represents
  a normal quick control result because one cold model request was much slower.
- **9.440-second observed P95:** the slowest measured case in this small sample. It includes local
  model startup and is not a production capacity claim.

## Why 0.45 is used

Similarity is a relevance score, not a probability. The tested Arabic IMTITHAL question scored
0.4878 and returned useful evidence, while the wrong-platform supplier question scored 0.4224 and
fell below the threshold. This makes 0.45 a reasonable transparent prototype starting point. A
larger human-reviewed bilingual dataset is required before changing it for production.

## Why Recall@5, Precision@5, and MRR are not reported

Those ranked retrieval metrics require relevance labels for every candidate position. The current
runner stores and validates the leading authorized result, so claiming those metrics would invent
data. The report states this limitation honestly.

## What the report does not prove

It does not certify production accuracy, high concurrency, public-network security, or every
possible Arabic phrasing. It proves the accepted local prototype path with the available synthetic
dataset and records the remaining evaluation work clearly.

## Short speaking version

"I ran nine real local cases through FastAPI, Supabase, pgvector, and Ollama. All nine passed.
Every supported question retrieved the correct platform guide and included a verified citation.
Wrong-platform and unsupported questions safely fell back. Platform, tenant, and injection tests
also passed. The mean response time was 2.356 seconds, while the median was 0.470 seconds because
the first local model call took 9.440 seconds to warm up. No sensitive data was exposed."
