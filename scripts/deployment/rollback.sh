#!/usr/bin/env bash
# Application rollback to the previous release. Does NOT touch the database.
# Usage: rollback.sh            -> previous release recorded by deploy.sh
#        rollback.sh <backend-image> <edge-image>   -> explicit versions
set -euo pipefail
. "$(dirname "$0")/common.sh"
cd "$APP_DIR"

if [ -n "${1:-}" ]; then
  require_immutable "$1"; require_immutable "${2:?edge image}"
  printf 'BACKEND_IMAGE=%s\nEDGE_IMAGE=%s\n' "$1" "$2" > "$RELEASES_DIR/rollback.env"
  TARGET="$RELEASES_DIR/rollback.env"
else
  TARGET="$RELEASES_DIR/previous.env"
fi
load_release "$TARGET"
log "rolling back application to ${BACKEND_IMAGE}"
log "NOTE: database migrations applied by the newer release remain in place."
compose up -d --remove-orphans backend worker beat nginx
wait_healthy backend 120
cp "$TARGET" "$RELEASES_DIR/current.env"
"$(dirname "$0")/healthcheck.sh"
log "rollback complete"
