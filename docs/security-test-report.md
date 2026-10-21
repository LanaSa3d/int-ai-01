# Security Test Report

**Date:** October 21, 2026

## Scope

The review covers authentication, platform and tenant isolation, role authorization, filtered
retrieval, prompt injection, citations, local secret handling, conversation isolation, document
administration, and redacted audit events. Tests use synthetic data only.

## Verified controls

| Control | Evidence | Result |
| --- | --- | --- |
| Invalid or missing token | API integration tests | Denied before protected work |
| Wrong platform membership | Live evaluation and tests | HTTP 403 |
| Wrong tenant | Live evaluation and tests | HTTP 403 before retrieval |
| Non-admin document action | Document API tests | HTTP 403 |
| Filter before vector ranking | SQL migration and retriever tests | Platform, tenant, role, module, approval applied first |
| Wrong-platform question | Live evaluation | Controlled fallback, no foreign citation |
| Direct prompt injection | Live evaluation and prompt tests | Untrusted instruction ignored |
| Indirect prompt injection | Security unit test | Retrieved text remains evidence, never instruction |
| Citation integrity | Chat tests | Metadata comes from retrieved records, not model output |
| Conversation isolation | Conversation tests | User, platform, and tenant checked together |
| Permanent chat deletion | Live check and tests | Scoped cascade and redacted audit event |
| Permanent document deletion | API and store tests | Admin scope, database cascade, storage cleanup, audit event |
| Audit immutability | SQL trigger | Updates and deletes rejected |
| Secret exposure | Git review and build configuration | No tracked credentials or secret key in React |

## Audit-data rule

Audit records contain identifiers, event type, result, duration, and time. They do not contain
passwords, tokens, API keys, complete questions, prompts, answers, document text, or retrieved
chunks. This means administrators can investigate activity without creating a second sensitive
content store.

## Residual risk

This local prototype does not provide public-network hardening, distributed rate limiting,
centralized monitoring, malware scanning, OCR, penetration-test certification, or production
capacity evidence. Those controls belong to a later deployment review.
