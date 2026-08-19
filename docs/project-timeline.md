# INT-AI-01 Project Timeline

**Proposed project period:** August 10 to September 27, 2026  
**Internship period:** August 10 to October 10, 2026 - the remaining internship time is not assigned to this project  
**Review cadence:** Weekly  
**Last updated:** August 19, 2026

This is a proposed project schedule for discussion with APTWatch. The specification does not state a project deadline, so the supervisor should confirm or adjust the September 27 target.

## Timeline overview

```mermaid
gantt
    title INT-AI-01 Platform-Aware RAG Chatbot
    dateFormat YYYY-MM-DD
    axisFormat %b %d

    section Foundation
    Specification and scope review            :done, w1, 2026-08-10, 7d
    Architecture and simple project plan        :active, w2, 2026-08-17, 7d

    section Build
    Supabase tables and user access              :w3, 2026-08-24, 7d
    Document upload and search                   :w4, 2026-08-31, 7d
    Answers, citations, and safe fallback        :w5, 2026-09-07, 7d

    section Finish
    React pages, Arabic, and English              :w6, 2026-09-14, 7d
    Tests, Docker, documents, and final demo      :w7, 2026-09-21, 7d
```

## Weekly plan and demonstration target

| Week | Dates | Main objective | Demonstration for weekly review | Status |
| --- | --- | --- | --- | --- |
| 1 | Aug 10-16 | Understand the specification and establish the project foundation | Requirements summary, architecture direction, project structure | Complete |
| 2 | Aug 17-23 | Prepare the architecture, selected tools, timeline, and project foundation | Two platform configurations, health/readiness API, passing tests, architecture, timeline | In progress |
| 3 | Aug 24-30 | Set up Supabase and the basic tables and access rules | Demo users, platforms, tenants, roles, and protected data | Planned |
| 4 | Aug 31-Sep 6 | Upload documents, split their text, and make the text searchable | Upload and search synthetic IMTITHAL and EMDAD documents without mixing them | Planned |
| 5 | Sep 7-13 | Answer questions using document evidence | Answer with a citation, refuse unsupported questions, and handle a follow-up | Planned |
| 6 | Sep 14-20 | Build the minimum React chat and document-management pages | Login, chat, Arabic/English layout, citations, upload, delete, and re-index | Planned |
| 7 | Sep 21-27 | Test and prepare the final prototype | Security tests, evaluation, Docker startup, documentation, and final demo | Planned |

## Milestones

### Milestone 1 - Foundation review - August 20

- Requirements and mandatory/optional scope understood.
- Architecture and security boundaries documented.
- IMTITHAL and EMDAD configurations load separately.
- Health and readiness endpoints respond.
- Four automated tests, Ruff, and mypy pass.
- Technology choices and unresolved approvals are visible.

### Milestone 2 - Secure data foundation - August 30

- Supabase project configured.
- Schema and SQL migrations created.
- User access and membership rules tested.
- Initial RLS and cross-tenant denial tests present.

### Milestone 3 - Searchable knowledge base - September 6

- Synthetic documents can be uploaded and versioned.
- Chunks preserve citation and authorization metadata.
- Search returns only the correct platform, tenant, and role content.

### Milestone 4 - End-to-end RAG answer - September 13

- Supported questions return grounded, cited answers.
- Unsupported and wrong-platform questions return controlled fallbacks.
- Arabic, English, cross-language, and follow-up behavior is demonstrated.

### Milestone 5 - Minimum interfaces - September 20

- Chat and admin interfaces are usable.
- Arabic and English layouts are available.
- Citations and fallback states are visible.

### Milestone 6 - Complete prototype and handover - September 27

- Security and evaluation suites run.
- Audit events are safely recorded.
- The application starts with Docker.
- Acceptance demonstration completed.
- Technical, API, installation, administrator, user, security, and evaluation documentation completed.
- Presentation, demonstration video, and approved repository export prepared.

## Approval and schedule protection

- Supabase will be used for the prototype.
- Gemini embeddings and DeepSeek answer generation will be used only with synthetic documents during development.
- If API access is delayed, development will continue with synthetic documents and mock AI providers.
- Optional features will not replace required acceptance work.
- Each weekly review will demonstrate one small tested result and identify the following week's goal.
- September 28 to October 10 is intentionally outside the proposed project schedule. APTWatch may use it for feedback, requested corrections, or other internship work, but it is not presented as planned INT-AI-01 development time.
