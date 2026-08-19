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
| Answer model | DeepSeek `deepseek-v4-flash` | Writes grounded answers from the retrieved evidence |
| Testing | Pytest | Checks that each small feature works |
| Final setup | Docker | Runs the finished prototype in a consistent way |

## AI tools

We selected Gemini `gemini-embedding-001` for document search and DeepSeek `deepseek-v4-flash` for answer generation. The DeepSeek model will use its simpler non-thinking mode because the chatbot should answer from supplied evidence rather than perform long reasoning.

The project will need one backend-only Gemini key and one backend-only DeepSeek key. We will keep each AI call inside a small Python function and use mock versions in automated tests. We will not add LangChain or LlamaIndex unless the simple code becomes insufficient.

## Important security rule

React will only receive the Supabase publishable key. The Supabase secret key, Gemini key, and DeepSeek key will stay in the FastAPI backend and will never be committed to Git.

APTWatch has allowed us to create synthetic IMTITHAL and EMDAD documents based on the examples in the specification. Only synthetic data will be sent to external AI services. Real company or customer documents will not be used without separate approval.
