#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  echo ""
  echo "Stopping GramSetu services..."
  if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID" 2>/dev/null || true
    wait "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup INT TERM EXIT

# 1. Ensure .env exists with strong random secrets
if [[ ! -f .env ]]; then
  echo "Creating .env from .env.example..."
  cp .env.example .env
  JWT_VAL="$(openssl rand -hex 32)"
  URL_VAL="$(openssl rand -hex 32)"
  if [[ "$(uname)" == "Darwin" ]]; then
    sed -i '' "s/^JWT_SECRET=$/JWT_SECRET=${JWT_VAL}/" .env
    sed -i '' "s/^SIGNED_URL_SECRET=$/SIGNED_URL_SECRET=${URL_VAL}/" .env
  else
    sed -i "s/^JWT_SECRET=$/JWT_SECRET=${JWT_VAL}/" .env
    sed -i "s/^SIGNED_URL_SECRET=$/SIGNED_URL_SECRET=${URL_VAL}/" .env
  fi
fi

# 2. Ensure backend venv & dependencies
if [[ ! -d backend/.venv ]]; then
  echo "Setting up Python virtual environment..."
  (cd backend && uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev]")
fi

# 3. Ensure frontend dependencies
if [[ ! -d frontend/node_modules ]]; then
  echo "Installing frontend dependencies..."
  (cd frontend && pnpm install)
fi

# 4. Run database migrations
echo "Applying database migrations..."
(cd backend && .venv/bin/alembic upgrade head)

# 5. Seed demo data if requested or if schemes table is empty
SCHEME_COUNT="$(psql -d gramsetu -tAc "SELECT COUNT(*) FROM schemes;" 2>/dev/null || echo "0")"
if [[ "${1:-}" == "--seed" || "$SCHEME_COUNT" == "0" ]]; then
  echo "Seeding demonstration data..."
  (cd backend && .venv/bin/python -m scripts.seed_demo)
fi

# 6. Start backend & frontend on localhost
echo "Starting FastAPI backend on http://127.0.0.1:8000 ..."
(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

echo "Starting Next.js PWA on http://127.0.0.1:3000 ..."
(cd frontend && pnpm dev --hostname 127.0.0.1 --port 3000) &
FRONTEND_PID=$!

echo ""
echo "GramSetu is running:"
echo "  Frontend PWA : http://127.0.0.1:3000"
echo "  API Docs     : http://127.0.0.1:8000/api/v1/docs"
echo "Press Ctrl+C to stop both servers."
echo ""

wait "$BACKEND_PID" "$FRONTEND_PID"
