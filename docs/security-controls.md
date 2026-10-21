# Security Controls

## Authentication and authorization

Supabase Auth verifies the bearer token. FastAPI loads active platform, tenant, and role
memberships from trusted storage. SQL retrieval filters approval, platform, tenant, role, and
module before vector ranking. The language model never chooses access.

RLS protects memberships, documents, chunks, conversations, messages, citations, feedback, and
audit reads. Backend-only writes use the local service credential after FastAPI checks trusted
scope. React receives only the publishable Supabase key.

## Grounding and prompt injection

Questions, previous questions, and document contents are marked as untrusted in the model prompt.
The model receives only approved authorized evidence. It must return `INSUFFICIENT_EVIDENCE` when
evidence cannot answer the question. Python converts that marker into the platform-specific
fallback. Citations come from retrieved database metadata, never model output.

## Isolation and history

Conversations belong to one authenticated user, platform, and tenant. The server loads at most six
recent messages. Cross-platform and cross-tenant attempts fail before retrieval. Fallback answers
cannot carry citations.

Deleting history uses the same four-part scope: conversation ID, authenticated user, platform, and
tenant. The service credential performs the database action only after FastAPI verifies membership.
Related messages, citations, and feedback are removed by database cascade.

## Audit redaction

Audit events contain identifiers, event type, result, duration, and time. They never contain
passwords, tokens, keys, complete questions, prompts, answers, document contents, or retrieved
chunks. A database trigger rejects update and delete, making the table append-only.

## Data handling

Only repository synthetic documents and temporary local accounts are permitted. `.env`, frontend
runtime settings, and demonstration accounts remain ignored. Docker images exclude these files.
