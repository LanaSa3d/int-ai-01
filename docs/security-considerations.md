# Security Considerations

## Implemented prototype controls

- Supabase verifies identity; FastAPI loads trusted platform, tenant, and role membership.
- PostgreSQL filters platform, tenant/shared scope, role, approval, module, and version before
  vector ranking.
- Row Level Security protects tenant-owned records.
- The model receives only authorized evidence and never decides authorization.
- Answers use verified citations or a controlled fallback.
- Direct and indirect prompt injection are treated as untrusted data.
- Audit events store identifiers, outcomes, timing, and safe reason codes, not full questions,
  answers, prompts, chunks, tokens, or keys.
- Local credentials and demonstration accounts are ignored by Git.

## Deployment responsibilities

Production use still requires managed secrets, TLS, encrypted backups, malware scanning,
central monitoring, retention rules, capacity testing, dependency monitoring, and an approved
incident-response process. This internship prototype uses synthetic content only.
