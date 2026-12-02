#!/usr/bin/env bash
# Restore a PostgreSQL dump. DESTRUCTIVE: replaces the current database contents.
# Usage: restore-db.sh <dump-file> --yes-replace-database
# Always restore into a scratch environment first when verifying backups (see backup-and-restore.md).
set -euo pipefail
DUMP="${1:?dump file}"; CONFIRM="${2:-}"
[ "$CONFIRM" = "--yes-replace-database" ] || { echo "refusing: pass --yes-replace-database to confirm" >&2; exit 1; }
[ -f "$DUMP" ] || { echo "not found: $DUMP" >&2; exit 1; }

APP_DIR="${APP_DIR:-/srv/plastic}"
set -a; . "${APP_DIR}/.env"; set +a
[ -f "${APP_DIR}/releases/current.env" ] && { set -a; . "${APP_DIR}/releases/current.env"; set +a; }
C="docker compose -f ${APP_DIR}/docker-compose.prod.yml --project-directory ${APP_DIR}"

if [ -f "${DUMP}.sha256" ]; then (cd "$(dirname "$DUMP")" && sha256sum -c "$(basename "$DUMP").sha256"); fi

echo "stopping application services (data stores stay up)"
$C stop backend worker beat nginx
echo "taking a safety dump of the current database first"
APP_DIR="$APP_DIR" BACKUP_DIR="${APP_DIR}/backups/pre-restore" "${APP_DIR}/scripts/backup/backup-db.sh"

echo "restoring"
$C exec -T postgres pg_restore -U "${DB_USER:-plastic}" -d "${DB_NAME:-plastic_b2b}" \
  --clean --if-exists --no-owner --exit-on-error < "$DUMP"

echo "starting application"
$C up -d backend worker beat nginx
echo "restore complete - run scripts/deployment/healthcheck.sh"
