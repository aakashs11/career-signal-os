#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-dev}"
SQLITE_PATH="$ROOT_DIR/.local/jobfit.db"
DB_MODE=""
EFFECTIVE_DATABASE_URL=""
START_COUNCIL=""

print_usage() {
  cat <<'EOF'
Usage:
  ./scripts/run_local.sh            # setup + run backend and frontend
  ./scripts/run_local.sh setup      # setup only (db, deps, migrations)
  ./scripts/run_local.sh dev        # setup + run backend and frontend
  ./scripts/run_local.sh resume-dev # run Resume Studio frontend only
EOF
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1"
    exit 1
  fi
}

if [[ "$MODE" != "setup" && "$MODE" != "dev" && "$MODE" != "resume-dev" ]]; then
  print_usage
  exit 1
fi

cd "$ROOT_DIR"

require_cmd node
require_cmd python3
require_cmd npm

if [[ "$MODE" == "resume-dev" ]]; then
  if [[ ! -f ".env" ]]; then
    cp .env.example .env
    echo "Created .env from .env.example"
  fi
  cd apps/web
  npm install
  npm run dev
  exit 0
fi

require_cmd make

if [[ ! -f ".env" ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

set -a
source .env
set +a

LOCAL_DB_MODE="${LOCAL_DB_MODE:-sqlite}"
START_COUNCIL="${START_COUNCIL_BRIDGE:-false}"

if [[ "$LOCAL_DB_MODE" == "postgres" ]]; then
  if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
    echo "LOCAL_DB_MODE=postgres requires Docker. Either start Docker or use LOCAL_DB_MODE=sqlite."
    exit 1
  fi
  DB_MODE="postgres"
  EFFECTIVE_DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://jobfit:jobfit@localhost:5432/jobfit}"
else
  DB_MODE="sqlite"
  mkdir -p "$ROOT_DIR/.local"
  if [[ "${DATABASE_URL:-}" == sqlite* ]]; then
    EFFECTIVE_DATABASE_URL="${DATABASE_URL}"
  else
    EFFECTIVE_DATABASE_URL="sqlite+pysqlite:///$SQLITE_PATH"
  fi
fi
export DATABASE_URL="$EFFECTIVE_DATABASE_URL"
export REVIEW_MODE_DEFAULT="${REVIEW_MODE_DEFAULT:-single}"

echo "Installing dependencies..."
make bootstrap

if [[ "$START_COUNCIL" == "true" ]]; then
  echo "Installing optional council bridge dependencies..."
  make council-install
fi

if [[ "${PLAYWRIGHT_FALLBACK_ENABLED:-true}" == "true" ]]; then
  echo "Ensuring Playwright browser is available..."
  (
    cd apps/api
    . .venv/bin/activate
    python -m playwright install chromium >/dev/null
  )
fi

if [[ "$DB_MODE" == "postgres" ]]; then
  echo "Starting local Postgres..."
  make db-up
  echo "Applying database migrations..."
  make backend-migrate
else
  echo "Docker not available. Using SQLite fallback at $SQLITE_PATH"
  cd apps/api
  . .venv/bin/activate
  python -m app.scripts.init_db
  cd "$ROOT_DIR"
fi

if [[ "$MODE" == "setup" ]]; then
  echo "Setup complete."
  echo "Run ./scripts/run_local.sh dev to start backend + frontend."
  exit 0
fi

echo "Starting backend and frontend..."

cleanup() {
  echo
  echo "Stopping local services..."
  kill "${COUNCIL_PID:-}" "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

if [[ "$START_COUNCIL" == "true" ]]; then
  (
    node apps/council-bridge/server.mjs
  ) &
  COUNCIL_PID=$!
fi

(
  cd apps/api
  . .venv/bin/activate
  DATABASE_URL="$EFFECTIVE_DATABASE_URL" uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
) &
BACKEND_PID=$!

(
  cd apps/web
  npm run dev
) &
FRONTEND_PID=$!

if [[ "$START_COUNCIL" == "true" ]]; then
  echo "Council:  http://localhost:8090"
fi
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "Database: $DB_MODE ($EFFECTIVE_DATABASE_URL)"
echo "Press Ctrl+C to stop."

while true; do
  if [[ "$START_COUNCIL" == "true" ]] && ! kill -0 "$COUNCIL_PID" 2>/dev/null; then
    echo "Council bridge process exited."
    exit 1
  fi
  if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
    echo "Backend process exited."
    exit 1
  fi
  if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
    echo "Frontend process exited."
    exit 1
  fi
  sleep 2
done
