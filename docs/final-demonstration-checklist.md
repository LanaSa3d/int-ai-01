# Final Demonstration Checklist

## Before the meeting

- Start Docker Desktop and Ollama.
- Run `npx supabase start`, then `docker compose up -d`.
- Confirm `docker compose ps` shows API and frontend healthy.
- Open the PowerPoint, speaking guide, interface, and Swagger.
- Keep credentials, `.env`, terminals containing keys, and unrelated files off screen.

## Demonstration order

1. Sign in to IMTITHAL. Ask `How do I assign a control owner?` and show its citation.
2. Ask a follow-up in the same conversation, create a new chat, then reopen the first.
3. Use thumbs up and save an optional synthetic note.
4. Sign out, choose EMDAD, and ask `How do I create a supplier?` Show its citation.
5. Sign out, return to IMTITHAL, and ask `How do I create a supplier?` Show fallback true and no
   EMDAD citation.
6. If asked, open Swagger and explain authentication, retrieval filtering, and redacted audit.

## Backup

If live AI is slow, use the final slides and speaking guide. If React is unavailable, use Swagger.
If Docker or Ollama fails, state that the live service is unavailable and show the verified test
and evaluation results. Do not claim a live result when a service is down.
