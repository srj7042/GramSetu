# GramSetu

**Your Farm. Your Benefits. Your Language.**

GramSetu is an AI-powered, multilingual (Hindi, English, Marathi), voice-first agricultural and government-benefit assistance Progressive Web Application (PWA) for Indian farmers.

## Architecture Overview
- **Frontend:** Next.js App Router, TypeScript, Tailwind CSS, PWA (`manifest.json`, `sw.js`), same-origin `/api/v1/*` BFF proxy.
- **Backend:** FastAPI modular monolith, Pydantic v2, SQLAlchemy 2.0, Alembic, OpenCV, ONNX Runtime, pypdf.
- **Database:** PostgreSQL 15+ with `pgvector` (384-d HNSW index) and Row-Level Security (RLS) policies.

## Local Setup

1. **Database (PostgreSQL + pgvector):**
   ```bash
   createdb gramsetu
   createdb gramsetu_test
   psql -d gramsetu -c 'CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'
   psql -d gramsetu_test -c 'CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'
   ```

2. **Environment:**
   Copy `.env.example` to `.env` and set strong random `JWT_SECRET` and `SIGNED_URL_SECRET` (minimum 32 characters).

3. **Backend:**
   ```bash
   cd backend
   uv venv .venv
   uv pip install --python .venv/bin/python -e ".[dev]"
   .venv/bin/alembic upgrade head
   .venv/bin/python -m scripts.seed_demo
   .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

4. **Frontend:**
   ```bash
   cd frontend
   pnpm install
   pnpm dev --hostname 127.0.0.1 --port 3000
   ```

## Demo Seed Accounts
Created only by `backend/scripts/seed_demo.py` (flagged `is_demo=True`):
- **Demo Farmer:** Phone `9999900001` / Password `DemoFarmer#2026`
- **Demo Admin:** Email `admin@gramsetu.local` / Password `DemoAdmin#2026`

## Running Tests
```bash
cd backend && .venv/bin/pytest -v
cd frontend && pnpm run build
```
