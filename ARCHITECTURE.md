# ScholarScout AI — Architecture

Strictly **zero-cost**, **CPU-only**, optimized for a **16 GB RAM Windows machine** with integrated graphics.

## System Topology

```text
Public Users
    |
    v
Cloudflare Pages (free static React + TypeScript + Vite SPA)
    |
    +---> Supabase Free PostgreSQL (pgvector + RLS; portable to local PostgreSQL)
    |
    v
Cloudflare Tunnel (outbound-only; Quick Tunnel for dev, named tunnel if domain available)
    |
    v
Local FastAPI Backend (127.0.0.1:8000 — ONLY this port is exposed through the tunnel)
    |
    +---> Ollama Local LLM (127.0.0.1:11434 — NEVER exposed publicly)
    |       Default: qwen2.5:3b-instruct-q4_K_M, 1 concurrent generation
    +---> Local Embeddings (sentence-transformers/all-MiniLM-L6-v2, CPU, small batches)
    +---> Modular Web Research Agent (Official Registry > RSS/Sitemaps > DuckDuckGo best-effort)
    +---> Eligibility Engine & Verification Tracker (Verified / Needs verification / Unavailable)
    +---> APScheduler Background Jobs (in-process; no Celery/Redis)
```

## Key Constraints & Tradeoffs

- **Zero Paid Services**: No OpenAI, Anthropic, paid search APIs, paid DB tiers, paid hosting, or credit-card-required core dependencies.
- **Availability Honesty**: This is **not** always-on production infrastructure.
  - The local Windows computer must stay powered on and connected to the internet for live AI responses, research, and backend APIs.
  - Temporary Cloudflare Quick Tunnel URLs change on restart.
  - Free-tier cloud services (Supabase Free, Cloudflare Pages/Tunnel) have usage quotas and no SLA.
- **Free-Tier Limits (to re-verify before deployment)**:
  - *Supabase Free*: Project may pause after inactivity; storage/bandwidth limits apply; pgvector supported.
  - *Cloudflare Pages Free*: Unlimited static bandwidth with build-minute/file-count caps; SPA routing via `public/_redirects`.
  - *Cloudflare Quick Tunnel*: Ephemeral `*.trycloudflare.com` URL, no custom domain, best-effort availability.

## Graceful Degradation Matrix

| Component Offline | User-Visible Behavior |
|---|---|
| Local backend / computer offline | Cloudflare Pages static frontend stays online and shows clear "backend temporarily unavailable" state; never fabricates results. |
| Ollama offline | Database search, filters, and saved opportunities remain functional; AI assistant displays "AI temporarily unavailable" state. |
| Web search unavailable | Uses registered official sources and stored records with `last_checked_at` timestamps; never pretends a fresh search succeeded. |
| Supabase unavailable | Displays explicit service-unavailable banner; never silently drops or fabricates user data. |

## Security Boundaries (Enforced Progressively Through Phases 2–10)

- Ollama (`127.0.0.1:11434`) is never exposed externally.
- Supabase service-role key, JWT secrets, and DB URLs stay strictly in `backend/.env` (never in `VITE_*` variables).
- Supabase Row Level Security (RLS) isolates user profiles, saved scholarships, and application tracking.
- Crawled web content is treated as **untrusted input** (prompt-injection sanitization, strict URL validation, size caps).
- CORS allowlist only, no wildcard origins with credentials.
- Single-slot semaphore (`OLLAMA_MAX_CONCURRENCY=1`) protects 16 GB RAM from OOM.
- Safe structured logging omits tokens, passwords, and personal user data.

## Reliability States

Every scholarship record carries one of three explicit states:
1. **Verified** — Confirmed against an official source.
2. **Needs verification** — Discovered but not fully confirmed.
3. **Unavailable** — Source currently unreachable or status cannot be established.

Expired scholarships are never shown as open, and missing deadlines are never invented. Every result exposes: official source URL, last checked timestamp, verification status, application status, and missing information where applicable.

## Implementation Phases

1. **Phase 1 — Frontend & Backend Foundation** *(in progress)*
2. **Phase 2 — Supabase Database & Authentication** (PostgreSQL + pgvector migrations, RLS, backup scripts, auth/RBAC)
3. **Phase 3 — Local Ollama Integration** (CPU config, single-concurrency semaphore, fallback behavior)
4. **Phase 4 — Scholarship Database & Search** (indexed paginated search, filters, expiry rules, source fields)
5. **Phase 5 — Official-Source Discovery & Verification** (source registry, RSS/sitemaps, DuckDuckGo best-effort, robots.txt, rate limits)
6. **Phase 6 — RAG & Eligibility Matching** (`all-MiniLM-L6-v2` local embeddings + pgvector + deterministic eligibility engine)
7. **Phase 7 — Chatbot & Scholarship Response Interface** (source-cited responses, prompt-injection guards, AI-offline UX)
8. **Phase 8 — Scheduled Monitoring** (APScheduler jobs, change/duplicate detection, failed-job logging, admin manual refresh)
9. **Phase 9 — Cloudflare Pages & Tunnel Deployment** (SPA build config, tunnel setup, `DEPLOYMENT.md`, optional Docker)
10. **Phase 10 — Security Testing, Performance Testing & Documentation** (rate limiting, prompt injection tests, RAM/CPU verification, final docs)
