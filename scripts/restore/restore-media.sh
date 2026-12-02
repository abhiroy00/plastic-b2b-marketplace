#!/usr/bin/env bash
# Restore media archives into the Docker volumes. DESTRUCTIVE for files with the same path.
# Usage: restore-media.sh <archive.tar.gz> --yes-overwrite-media
set -euo pipefail
ARCHIVE="${1:?archive}"; CONFIRM="${2:-}"
[ "$CONFIRM" = "--yes-overwrite-media" ] || { echo "refusing: pass --yes-overwrite-media to confirm" >&2; exit 1; }
[ -f "$ARCHIVE" ] || { echo "not found: $ARCHIVE" >&2; exit 1; }
PROJECT="${COMPOSE_PROJECT_NAME:-plastic-b2b}"
DIR="$(cd "$(dirname "$ARCHIVE")" && pwd)"; FILE="$(basename "$ARCHIVE")"
[ -f "${DIR}/${FILE}.sha256" ] && (cd "$DIR" && sha256sum -c "${FILE}.sha256")

docker run --rm -v "${PROJECT}_media:/media" -v "${PROJECT}_private_media:/private_media" \
  -v "${DIR}:/in:ro" alpine:3.22 tar -xzf "/in/${FILE}" -C /
echo "media restored from ${FILE}"
