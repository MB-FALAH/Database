#!/usr/bin/env bash
# Restore a dump into the database. Usage: scripts/restore.sh [file]
set -euo pipefail
cd "$(dirname "$0")/.."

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

FILE="${1:-}"
if [ -z "$FILE" ]; then
  FILE="$(ls -t backups/*.sql 2>/dev/null | head -n 1 || true)"
fi
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
  echo "No backup file found. Give a file path: scripts/restore.sh backups/moraa_20260101_120000.sql"
  exit 1
fi

echo "Restoring $FILE into $DB_NAME on $DB_HOST ..."
MYSQL_PWD="$DB_PASSWORD" mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
  -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\`"
MYSQL_PWD="$DB_PASSWORD" mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" "$DB_NAME" < "$FILE"
echo "Restore finished."
