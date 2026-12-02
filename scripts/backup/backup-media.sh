#!/usr/bin/env bash
# Archive the media and private_media volumes (uploads, KYC documents) with retention.
set -euo pipefail
APP_DIR="${APP_DIR:-/srv/plastic}"
BACKUP_DIR="${BACKUP_DIR:-${APP_DIR}/backups/media}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
PROJECT="${COMPOSE_PROJECT_NAME:-plastic-b2b}"

mkdir -p "$BACKUP_DIR"; chmod 700 "$BACKUP_DIR"
ts="$(date -u +%Y%m%dT%H%M%SZ)"
out="${BACKUP_DIR}/media-${ts}.tar.gz"

# Read-only mounts into a throwaway container; nothing is written to the volumes.
docker run --rm -v "${PROJECT}_media:/media:ro" -v "${PROJECT}_private_media:/private_media:ro" \
  -v "${BACKUP_DIR}:/out" alpine:3.22 \
  tar -czf "/out/media-${ts}.tar.gz" -C / media private_media
sha256sum "$out" > "${out}.sha256"
echo "media backup written: $out ($(du -h "$out" | cut -f1))"

if [ -n "${BACKUP_S3_URI:-}" ]; then
  aws s3 cp "$out" "${BACKUP_S3_URI%/}/media/" --sse AES256 --only-show-errors
fi
find "$BACKUP_DIR" -name 'media-*.tar.gz*' -mtime +"$RETENTION_DAYS" -delete
