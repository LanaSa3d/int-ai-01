# Technology Stack

We will use a simple stack that is close to Lana's existing skills and matches the project specification.

## Selected tools

| Part | Tool | What it does |
| --- | --- | --- |
| User interface | React, JavaScript, HTML, CSS | Builds the chat page and document-management page |
| Backend | Python and FastAPI | Receives questions, checks access, searches documents, and returns answers |
| Database platform | Supabase | Provides PostgreSQL, user login, file storage, and pgvector search |
| Database changes | SQL files | Makes every table and security rule visible and explainable |
| Embeddings | Gemini `gemini-embedding-001` | Makes Arabic and English document text searchable |
| Answer model | Gemini `gemini-3.5-flash-lite` | Recommended low-cost model for writing grounded answers |
| Testing | Pytest | Checks that each small feature works |
| Final setup | Docker | Runs the finished prototype in a consistent way |

## AI tools

We selected `gemini-embedding-001` for document search. For answer generation, the recommended model is `gemini-3.5-flash-lite` because it has a free development tier and low paid pricing.

Both models use the Gemini API, so the project needs only one AI provider and one backend API key. We will keep the AI calls inside small Python functions and use a mock version in automated tests. We will not add LangChain or LlamaIndex unless the simple code becomes insufficient.

## Important security rule

React will only receive the Supabase publishable key. Secret keys will stay in the FastAPI backend and will never be committed to Git.

APTWatch has allowed us to create synthetic IMTITHAL and EMDAD documents based on the examples in the specification. Real company or customer documents will not be used without separate approval.
