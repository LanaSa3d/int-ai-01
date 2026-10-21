# Setup Guide

## Requirements

- Windows PowerShell
- Git, Python 3.12, Node.js with npm
- Docker Desktop with the engine running
- Supabase CLI available through `npx`
- Ollama with `qwen3:8b` and `qwen3-embedding:0.6b`

## First setup

```powershell
git clone https://github.com/LanaSa3d/int-ai-01.git
cd int-ai-01
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"
cd frontend
npm install
cd ..
ollama pull qwen3:8b
ollama pull qwen3-embedding:0.6b
powershell -ExecutionPolicy Bypass -File .\scripts\prepare_weekly_demo.ps1
```

The preparation script starts Supabase, applies migrations, creates ignored local environment
files and synthetic demonstration accounts, then starts FastAPI and React. It does not print
passwords or tokens.

## Development start

```powershell
npx supabase start
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
cd frontend
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

Ollama must already be running. Port 5174 is used on this laptop because another app may use
5173. See `docs/docker-delivery.md` for the production-container path.

## Verification

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy app scripts/run_evaluation.py
cd frontend
npm run build
```

Use `npx supabase db lint --local` for SQL linting and
`.venv\Scripts\python.exe -m scripts.run_evaluation` for the live synthetic evaluation.
