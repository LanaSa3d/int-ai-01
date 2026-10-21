# Installation Guide

## Requirements

Install Git, Python 3.12, Node.js 22 or a compatible current LTS release, Docker Desktop, the
Supabase CLI, and Ollama. Keep Docker Desktop and Ollama running.

## First setup

```powershell
git clone https://github.com/LanaSa3d/int-ai-01.git
cd int-ai-01
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
cd frontend
npm install
cd ..
ollama pull qwen3:8b
ollama pull qwen3-embedding:0.6b
```

Do not commit `.env`, `frontend/.env.local`, or `frontend/public/demo-accounts.json`. The final
startup script creates local ignored configuration and temporary synthetic accounts.

## Start and stop

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_final_demo.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\stop_final_demo.ps1
```

Open the interface at `http://127.0.0.1:5174`, Swagger at `http://127.0.0.1:8000/docs`, and
Supabase Studio at `http://127.0.0.1:54323`.
