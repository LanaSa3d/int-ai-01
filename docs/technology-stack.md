# Technology Stack

We will use a simple stack that is close to Lana's existing skills and matches the project specification.

## Selected tools

| Part | Tool | What it does |
| --- | --- | --- |
| User interface | React, JavaScript, HTML, CSS | Builds the chat page and document-management page |
| Backend | Python and FastAPI | Receives questions, checks access, searches documents, and returns answers |
| Database platform | Local Supabase | Provides PostgreSQL, user login, file storage, and pgvector search on the development computer |
| Database changes | SQL files | Makes every table and security rule visible and explainable |
| Local model runner | Ollama | Runs both AI models on the development computer |
| Embeddings | `qwen3-embedding:0.6b` | Makes Arabic and English document text searchable without an external API |
| Answer model | `qwen3:8b` | Writes grounded Arabic and English answers from retrieved evidence |
| Testing | Pytest | Checks that each small feature works |
| Final setup | Docker | Runs the finished prototype in a consistent way |

## AI tools

APTWatch requires the AI models to run locally, so Ollama replaces the previously planned Gemini and DeepSeek APIs. Ollama runs `qwen3-embedding:0.6b` for document search and `qwen3:8b` for answer generation. The answer model uses non-thinking mode because the chatbot should answer from supplied evidence rather than perform long reasoning.

The project does not need external AI API keys. Each Ollama call remains inside a small Python class and automated tests use a mock local response. We will not add LangChain or LlamaIndex unless the simple code becomes insufficient.

## Important security rule

React will only receive the local Supabase publishable key. The Supabase secret key will stay in the FastAPI backend and will never be committed to Git.

APTWatch has allowed us to create synthetic IMTITHAL and EMDAD documents based on the examples in the specification. The models and data remain local during development. Real company or customer documents will not be used without separate approval.
