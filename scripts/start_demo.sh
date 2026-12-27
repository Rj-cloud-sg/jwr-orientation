#!/usr/bin/env bash
# Start everything for a demo: database, fresh demo people, backend and frontend.
# It DELETES all caregivers and results in the local database first. HR logins stay.
# Usage: bash scripts/start_demo.sh      Stop with Ctrl+C.
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate

docker compose up -d
echo "Waiting for the database..."
for try in {1..15}; do # the database needs a moment after it starts
  alembic upgrade head >/tmp/jwr-migrate.log 2>&1 && break
  if [ "$try" = 15 ]; then cat /tmp/jwr-migrate.log; echo "Could not reach the database."; exit 1; fi
  sleep 1
done

python -m scripts.seed_demo --reset
echo
echo "Open http://localhost:5173 when the servers are up. Ctrl+C stops both."
trap 'kill 0' EXIT
(cd frontend && npm run dev) &
uvicorn app.main:app
