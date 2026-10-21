# Local Database Design

The database runs on this computer through Supabase and Docker. The SQL migration is the saved recipe that can rebuild the same tables again.

## The ten tables

| Table | Simple purpose |
| --- | --- |
| `platforms` | Lists the supported platforms, currently IMTITHAL and EMDAD. |
| `tenants` | Represents separate customers or synthetic demonstration environments. |
| `roles` | Lists the roles a user may have, such as platform administrator or platform user. |
| `platform_memberships` | Connects an authenticated user to one platform, tenant, and role. This is trusted access information. |
| `documents` | Stores a document's platform, tenant scope, module, title, and allowed roles. |
| `document_versions` | Keeps each uploaded version, language, actual file type, storage path, and approval status. |
| `document_chunks` | Stores small searchable pieces of an approved version, citation information, and a local embedding. |
| `conversations` | Owns one chat for a verified user, platform, and tenant. |
| `messages` | Stores ordered user questions and assistant answers, including fallback state. |
| `citations` | Stores source metadata attached only to a saved assistant message. |
| `feedback` | Stores one rating and optional short note for an owned assistant message. |
| `audit_events` | Append-only, redacted event metadata for one platform and tenant. |

## How they connect

```mermaid
erDiagram
    PLATFORMS ||--o{ PLATFORM_MEMBERSHIPS : grants
    TENANTS ||--o{ PLATFORM_MEMBERSHIPS : contains
    ROLES ||--o{ PLATFORM_MEMBERSHIPS : assigns
    PLATFORMS ||--o{ DOCUMENTS : owns
    TENANTS ||--o{ DOCUMENTS : scopes
    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : has
    DOCUMENT_VERSIONS ||--o{ DOCUMENT_CHUNKS : splits_into
    PLATFORMS ||--o{ CONVERSATIONS : owns
    TENANTS ||--o{ CONVERSATIONS : scopes
    CONVERSATIONS ||--o{ MESSAGES : contains
    MESSAGES ||--o{ CITATIONS : cites
    MESSAGES ||--o| FEEDBACK : rated_by
    PLATFORMS ||--o{ AUDIT_EVENTS : records
```

Example: if Lana is a platform user for Tenant A in IMTITHAL, her membership permits only documents whose platform is IMTITHAL, whose tenant is Tenant A or explicitly shared, and whose allowed roles include platform user.

## Important security rules

- Row Level Security is enabled on all twelve exposed tables.
- A user cannot provide a role or tenant in a question and gain access. Those values come from `platform_memberships`.
- Shared documents use the explicit value `scope_type = 'shared'`; they are not accidentally treated as shared because data is missing.
- Only document versions marked `approved` may expose chunks to a signed-in user.
- The local embedding has exactly 1,024 values because that is what `qwen3-embedding:0.6b` produces.
- No insert, update, or delete policy has been opened to browser users yet. Later administration operations will pass through checked FastAPI endpoints.

## Files to know

- `supabase/config.toml` contains the local Supabase service configuration.
- `supabase/migrations/20260907091155_initial_schema.sql` creates the extension, tables, checks, indexes, and security policies.
- `supabase/seed.sql` inserts only synthetic platform and prototype role names.

The migration was applied, checked with the Supabase database linter, and rebuilt successfully using `npx supabase db reset`.

The October 21 migration `20261021090000_multiformat_documents.sql` extends the private Storage
bucket's MIME allowlist and the transactional `save_ingested_document` function to record PDF,
DOCX, TXT, or Markdown as the actual `file_type`. Existing document and chunk rows are untouched.
It was applied locally without resetting data, and synthetic TXT, Markdown, and DOCX uploads
plus DOCX re-indexing succeeded.

The conversation migrations `20261021100000_conversations.sql` and
`20261021101000_message_order.sql` create three RLS-protected tables and a stable message order.
The transactional `save_conversation_exchange` function is executable only by the backend service
role. It checks conversation ownership and scope before inserting a question, answer, and the
server's verified citations. A fallback cannot carry citations. Browser users have read-only
RLS access to their own active workspace conversations; no direct browser write policy exists.

Conversation deletion is exposed only through FastAPI. The backend deletion query matches the
conversation ID, authenticated user ID, platform, and tenant together. PostgreSQL cascades the
delete to messages, citations, and feedback. Migration
`20261021130000_conversation_deletion_audit.sql` permits a redacted `conversation_delete` audit
event while the audit row's conversation reference becomes null after the cascade.

`20261021110000_feedback_audit.sql` adds feedback and append-only audit events. Authenticated
users can read only feedback for their own visible assistant messages; only active platform
administrators can read audit events for their platform and tenant. Browser clients cannot write
either table directly. A database trigger rejects audit updates and deletes, including those
attempted with the server credential.

Document deletion is exposed only through FastAPI after an exact platform-administrator scope
check. Deleting the scoped `documents` row cascades through versions and chunks; the application
then removes each private Storage object. Migration
`20261021140000_document_deletion_audit.sql` permits the redacted `document_delete` event.

## Trusted context endpoint

`GET /api/v1/me/context` demonstrates the first authenticated backend flow:

1. The user sends a Supabase access token.
2. FastAPI asks local Supabase Auth to verify it.
3. FastAPI uses the same token to request active memberships.
4. Row Level Security ensures the request can read only that user's memberships.
5. FastAPI returns the verified user ID and trusted platform, tenant, and role values.

This endpoint was checked with a temporary synthetic user and IMTITHAL membership. The temporary data was removed after the successful check.

## Chat access enforcement

The chat request contains a platform in the URL and a tenant ID in its body. These values only select a context; they do not grant permission.

Before document retrieval, FastAPI checks for an exact active membership with both values. A user who has IMTITHAL access for Tenant A therefore cannot use the same token to query EMDAD or Tenant B. The server returns `403 Forbidden` before any passage is searched.

The live local check produced `200 OK` for an authorized IMTITHAL request, `403 Forbidden` for the wrong platform, and `403 Forbidden` for the wrong tenant. An EMDAD question sent through an authorized IMTITHAL context produced the platform-specific controlled fallback rather than an EMDAD answer.
