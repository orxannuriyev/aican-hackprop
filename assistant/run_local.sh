#!/bin/sh
# Local run: reads .env, uses local Postgres unless DATABASE_URL is already set.  PORT defaults to 8080.
cd "$(dirname "$0")" || exit 1
LOCAL_DB="$DATABASE_URL"
set -a; [ -f .env ] && . ./.env; set +a
export DATABASE_URL="${LOCAL_DB:-host=localhost dbname=hackprop_dev}"
exec .venv/bin/uvicorn app:app --host 127.0.0.1 --port "${PORT:-8080}" --log-level warning
