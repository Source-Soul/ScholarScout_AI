# ScholarScout AI

Zero-cost, privacy-friendly scholarship discovery and eligibility assistant designed for a **16 GB RAM Windows PC** (CPU-only AI inference via Ollama, free Cloudflare Pages frontend, Supabase Free PostgreSQL with pgvector, Cloudflare Tunnel).

See [ARCHITECTURE.md](./ARCHITECTURE.md) for the system design, free-tier constraints, graceful degradation rules, and implementation roadmap.

## Current Status

- **Phase 1 (Foundation)**: Backend FastAPI health/status API and React + TypeScript + Vite + Tailwind + shadcn/ui + React Router + TanStack Query frontend shell.
- **Not yet configured/tested**: Supabase database (Phase 2), local Ollama LLM (Phase 3), web research agent (Phase 5), RAG/embeddings (Phase 6), Cloudflare Tunnel/Pages deployment (Phase 9).

## Local Environment Notes (Windows)

- Node.js `v20.20.1` and npm `10.8.3` available on `PATH`.
- Python `3.14.0` installed at `C:\Users\prion\AppData\Local\Programs\Python\Python314\python.exe` (note: your system `PATH` currently contains a truncated Python entry, so invoking the full path is reliable when creating `.venv`).
- `ollama`, `cloudflared`, and `docker` are not yet installed (required only in later phases).

## Quick Start (Phase 1)

### 1. Backend
```powershell
cd backend
# Create virtual environment using Python 3.14 (or your active Python 3.11+ interpreter)
C:\Users\prion\AppData\Local\Programs\Python\Python314\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Run tests:
```powershell
pytest
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Build static bundle (for Cloudflare Pages):
```powershell
npm run build
```

## Documentation Policy

Concise project documentation is limited to:
- `README.md` (setup & quickstart)
- `ARCHITECTURE.md` (design, constraints, phases)
- `AI_AGENT.md` (added in later phases)
- `DEPLOYMENT.md` (added in Phase 9)
- `.env.example` (environment variable template)
