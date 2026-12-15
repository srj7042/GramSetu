# GramSetu

**Your Farm. Your Benefits. Your Language.**

GramSetu is an AI-powered, multilingual (**English**, **हिन्दी**, **मराठी**), voice-first agricultural and multi-sector government-benefit assistance Progressive Web Application (PWA) for Indian citizens and farmers.

## Key Modules
- **Farmer & Citizen Onboarding (`/`, `/auth`, `/onboarding`, `/profile`):** Database-backed language switching (`en`, `hi`, `mr`), Argon2 + `HttpOnly` cookie sessions, profile & multi-farm management (`/farms`), no Aadhaar or bank details required.
- **Yojana Mitra (`/schemes`, `/schemes/[id]`):** Multi-sector government scheme discovery across **15 sectors** (Agriculture, Education, Healthcare, Women & Child, Housing, Banking & Insurance, Business & Entrepreneurship, Employment, Social Welfare, Infrastructure, Clean Energy & Sanitation, Tribal & Minority, Senior Citizens & Disability, Digital Inclusion, Fisheries & Livestock) covering Central, State, and UT schemes. Deterministic rule engine with matching/missing/unmet criteria, document checklists, version history, unverified/outdated warnings, and official portal redirects.
- **Smart Krishi (`/crop-assistant`):** OpenCV image quality validation, JPEG compression & thumbnailing, private HMAC-signed media URLs, configurable `crop_models` ONNX registry, honest `model_unavailable` / `low_confidence` handling, and expert escalation.
- **GramSetu Saathi & Agricultural RAG (`/assistant`):** Works with **zero external API keys** via `pgvector` cosine retrieval over verified ICAR advisories, deterministic scheme routing, pesticide dosage safety guard, and browser Web Speech API fallback (with optional `BHASHINI_*` and `GEMINI_API_KEY` / `OPENAI_API_KEY` support).
- **Admin Portal (`/admin/schemes`, `/admin/models-knowledge`):** Add new sectors (`POST /api/v1/admin/sectors`) and schemes without code changes, run live HTTP source verification (`POST /api/v1/admin/schemes/{id}/verify-source`), manage `crop_models`, ingest PDF/text knowledge sources, and review audit logs.

## Architecture Overview
- **Frontend:** Next.js App Router, TypeScript, Tailwind CSS v4 (`@tailwindcss/postcss`), PWA (`manifest.json`, `sw.js`), same-origin `/api/v1/*` BFF proxy.
- **Backend:** FastAPI modular monolith, Pydantic v2, SQLAlchemy 2.0, Alembic, OpenCV, ONNX Runtime, `pypdf`.
- **Database:** PostgreSQL 15+ with `pgvector` (384-d HNSW index) and Row-Level Security (RLS) policies.

## Quick Start (Single Command)

Ensure PostgreSQL 15+ with `pgvector` is running and `gramsetu` / `gramsetu_test` databases exist:

```bash
createdb gramsetu
createdb gramsetu_test
psql -d gramsetu -c 'CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'
psql -d gramsetu_test -c 'CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'
```

Then run:

**macOS / Linux:**
```bash
./run.sh
```

**Windows (PowerShell or Command Prompt):**
```powershell
.\run.ps1
```
*(or double-click `run.bat`; if your Windows PostgreSQL `postgres` user has a password, update `DATABASE_URL` in `.env` first.)*

`./run.sh` automatically creates `.env` (if missing), sets up `backend/.venv` and `frontend/node_modules`, runs `alembic upgrade head`, seeds demonstration data if empty (pass `./run.sh --seed` to re-run seeding), and starts:
- **Frontend PWA:** `http://127.0.0.1:3000`
- **Backend API Docs:** `http://127.0.0.1:8000/api/v1/docs`

## Demo Seed Accounts
Created only by `backend/scripts/seed_demo.py` (flagged `is_demo=True`):
- **Demo Farmer:** Phone `9999900001` / Password `DemoFarmer`
- **Demo Admin:** Email `admin@gramsetu.local` / Password `DemoAdmin`

## Running Tests & Typechecks
```bash
cd backend && .venv/bin/pytest -v
cd frontend && ./node_modules/.bin/tsc --noEmit
cd frontend && pnpm run build
```

## Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) — Modular monolith & security controls
- [DATABASE.md](DATABASE.md) — 20+ normalized tables, pgvector HNSW, and RLS policies
- [API.md](API.md) — `/api/v1` REST endpoints
- [SOURCES.md](SOURCES.md) — Verified government portals & agricultural sources
- [PRODUCT.md](PRODUCT.md) & [DESIGN.md](DESIGN.md) — Product truth & Village Milestone & Wayfinder design tokens
