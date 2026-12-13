#!/usr/bin/env bash
# Dump the Moraa University database to backups/moraa_YYYYmmdd_HHMMSS.sql
set -euo pipefail
cd "$(dirname "$0")/.."

# Load settings from backend/.env when present.
if [ -f backend/.env ]; then
  set -a
  # shellcheck disable=SC1091
  . backend/.env
  set +a
fi

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_NAME="${DB_NAME:-moraa_university}"

mkdir -p backups
FILE="backups/moraa_$(date +%Y%m%d_%H%M%S).sql"

MYSQL_PWD="$DB_PASSWORD" mysqldump \
  -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
  --single-transaction --routines --triggers \
  "$DB_NAME" > "$FILE"

echo "Backup written to $FILE"
