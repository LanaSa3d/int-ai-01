# Docker Delivery

## Chosen layout

Docker Compose runs FastAPI and the production React site. Local Supabase continues to run
through the Supabase CLI and Docker Desktop because that CLI already manages its database,
authentication, storage, migrations, and persistent Docker volumes. Ollama stays on the Windows
host so its downloaded models remain available without copying them into an image.

The containers reach both host services through `host.docker.internal`. The browser still reaches
Supabase at port 54321 and FastAPI at port 8000. No secret appears in an image or tracked Compose
file. Compose reads the ignored root `.env` at runtime.

## Prerequisites

- Docker Desktop engine running
- Ollama running with `qwen3:8b` and `qwen3-embedding:0.6b`
- Local Supabase CLI dependencies installed
- Ignored `.env` populated by `scripts/prepare_weekly_demo.ps1`

## Start

Stop the non-Docker FastAPI and React development processes if they occupy ports 8000 or 5174.
Then run from the project root:

```powershell
npx supabase start
npx supabase migration up --local --yes
docker compose up --build -d
docker compose ps
```

Open:

- Interface: `http://127.0.0.1:5174`
- Swagger: `http://127.0.0.1:8000/docs`
- Supabase Studio: `http://127.0.0.1:54323`

## Stop and restart

```powershell
docker compose down
npx supabase stop
```

`docker compose down` does not remove Supabase data. `npx supabase stop` preserves the local
Supabase Docker volumes by default. Do not add `--no-backup` when the local data must remain.

For a later restart:

```powershell
npx supabase start
docker compose up -d
```

## Health checks

```powershell
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
Invoke-WebRequest http://127.0.0.1:5174
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

The readiness response should include both `imtithal` and `emdad`. Docker Compose reports the API
and frontend as healthy after their checks pass.

## Persistent data and secrets

Supabase owns persistent local Docker volumes. Ollama owns its model files on Windows. FastAPI
and React containers are replaceable and have no writable project data. Keep `.env`,
`frontend/.env.local`, and `frontend/public/demo-accounts.json` untracked. The React image receives
only the public Supabase browser key; the backend secret is supplied only to the API container at
runtime.
