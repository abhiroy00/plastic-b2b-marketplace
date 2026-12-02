#!/usr/bin/env bash
# Logical PostgreSQL backup (pg_dump custom format, compressed) with retention.
# Optional off-instance copy to encrypted S3 when BACKUP_S3_URI is set (incurs AWS charges).
set -euo pipefail
APP_DIR="${APP_DIR:-/srv/plastic}"
BACKUP_DIR="${BACKUP_DIR:-${APP_DIR}/backups/db}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
set -a; . "${APP_DIR}/.env"; set +a
[ -f "${APP_DIR}/releases/current.env" ] && { set -a; . "${APP_DIR}/releases/current.env"; set +a; }

mkdir -p "$BACKUP_DIR"; chmod 700 "$BACKUP_DIR"
ts="$(date -u +%Y%m%dT%H%M%SZ)"
out="${BACKUP_DIR}/db-${ts}.dump"

docker compose -f "${APP_DIR}/docker-compose.prod.yml" --project-directory "$APP_DIR" exec -T postgres \
  pg_dump -U "${DB_USER:-plastic}" -d "${DB_NAME:-plastic_b2b}" --format=custom --compress=6 > "${out}.partial"
mv "${out}.partial" "$out"
[ -s "$out" ] || { echo "backup is empty" >&2; exit 1; }
sha256sum "$out" > "${out}.sha256"
echo "backup written: $out ($(du -h "$out" | cut -f1))"

if [ -n "${BACKUP_S3_URI:-}" ]; then
  aws s3 cp "$out" "${BACKUP_S3_URI%/}/db/" --sse AES256 --only-show-errors
  aws s3 cp "${out}.sha256" "${BACKUP_S3_URI%/}/db/" --sse AES256 --only-show-errors
  echo "copied to ${BACKUP_S3_URI}"
fi

find "$BACKUP_DIR" -name 'db-*.dump*' -mtime +"$RETENTION_DAYS" -delete
