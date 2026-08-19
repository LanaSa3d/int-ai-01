# Project Decisions

## Confirmed

- Use Supabase for the prototype.
- Create synthetic IMTITHAL and EMDAD documents based on the examples in the specification.
- Use Gemini `gemini-embedding-001` for embeddings.
- Use DeepSeek `deepseek-v4-flash` in non-thinking mode for answer generation.
- Keep September 27 as the proposed project deadline for now.
- Store the project in a private repository under Lana's GitHub account.
- Use `apt.alaasi.dev` for a private review deployment when the first useful demo is ready.

## Safety boundary

- Keep the GitHub repository private.
- Protect the review deployment so it is not a public project showcase.
- Send only synthetic data to Gemini and DeepSeek. Real APTWatch or customer documents need separate approval.
- Keep all API keys in backend environment variables and never commit them.
