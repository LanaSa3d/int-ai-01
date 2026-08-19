# Decision 0002: Use Supabase

## Status

Accepted for the prototype.

## Context

The project requires PostgreSQL, vector storage, authentication, file upload, role-aware access, and a simple development workflow. The intern already has project experience with Supabase, PostgreSQL, SQL, React, JavaScript, and Python and must be able to explain every part of the implementation.

## Decision

Use Supabase for:

- PostgreSQL structured data;
- pgvector document embeddings;
- user authentication;
- uploaded document storage;
- Row Level Security;
- SQL migrations and local reproducibility.

Keep FastAPI for:

- validating trusted request context;
- parsing, cleaning, and chunking documents;
- generating embeddings;
- orchestrating filtered retrieval;
- building grounded prompts;
- calling the configured LLM;
- validating answers and building citations;
- redacted audit and evaluation logic.

Keep React for the chat and administration interfaces.

## Security rules

- The frontend may use only the publishable Supabase key.
- Backend secret or service-role keys are environment secrets and never enter frontend code.
- Every exposed tenant-owned table has Row Level Security enabled.
- User identity is verified from the Supabase access token.
- Platform, tenant, and application role are loaded from membership tables.
- Vector search applies authorization filters inside PostgreSQL.

## Conditions

- No real or confidential documents will be used until APTWatch confirms they are approved.
- Secret keys will remain in local environment variables and will not be committed.
- A mock AI provider will be used until the approved LLM is known.

## Consequences

This choice reduces custom authentication and database infrastructure and stays close to the intern's existing skills. It also introduces reliance on Supabase APIs, so application-level interfaces will keep the RAG pipeline replaceable and SQL migrations will preserve portability to PostgreSQL and self-hosted Supabase.
