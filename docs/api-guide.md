# API Guide

Swagger is available at `http://127.0.0.1:8000/docs`. Except for health and readiness, endpoints
require a valid local Supabase bearer token. The platform in the URL and tenant in the request do
not grant access; FastAPI checks them against trusted active memberships.

## Service

- `GET /api/v1/health` confirms the FastAPI process is alive.
- `GET /api/v1/ready` lists configured platforms.
- `GET /api/v1/me/context` returns the verified user ID and active memberships.

## Stateless question

`POST /api/v1/platforms/{platform_id}/chat/query` accepts `question`, `language`, `tenant_id`, and
an optional `module`. It returns `answer`, verified `citations`, and `fallback`. This compatibility
endpoint does not persist a conversation.

## Saved conversations

- `POST /api/v1/platforms/{platform_id}/conversations` creates a scoped conversation.
- `GET /api/v1/platforms/{platform_id}/conversations` lists the signed-in user's chats.
- `GET /api/v1/platforms/{platform_id}/conversations/{id}` loads messages and feedback.
- `DELETE /api/v1/platforms/{platform_id}/conversations/{id}` permanently deletes one owned chat.
- `POST /api/v1/platforms/{platform_id}/conversations/{id}/query` answers and saves an exchange.

The query endpoint loads at most six recent messages and uses earlier user questions only for
reference resolution. Client-supplied history cannot replace stored history. Deletion requires the
same authenticated user, platform, and tenant scope. Database cascades remove that chat's messages,
citations, and feedback; a redacted deletion event remains in the immutable audit log.

## Feedback and audit

`POST /api/v1/platforms/{platform_id}/conversations/{conversation_id}/messages/{message_id}/feedback`
accepts rating `1` or `-1` and an optional comment up to 500 characters. The target must be an
assistant message owned by the user in the exact workspace.

`GET /api/v1/platforms/{platform_id}/audit-events` requires an active platform administrator and
returns at most 100 recent redacted events for the requested tenant.

## Knowledge base

- `POST /api/v1/platforms/{platform_id}/documents` uploads PDF, DOCX, TXT, or Markdown.
- `GET /api/v1/platforms/{platform_id}/documents` lists versions.
- `POST /api/v1/platforms/{platform_id}/document-versions/{id}/reindex` rebuilds chunks.
- `POST /api/v1/platforms/{platform_id}/documents/{id}/retire` excludes versions from retrieval.
- `DELETE /api/v1/platforms/{platform_id}/documents/{id}` permanently removes the scoped
  document, dependent versions and chunks, and private source files.

All document operations require an active `platform_admin` membership.
