#!/usr/bin/env bash
# Deploy a release on the EC2 instance. Invoked by the deploy workflow through AWS Systems Manager.
# Usage: deploy.sh <backend-image> <edge-image>
#
# Order: validate -> backup -> pull -> start data stores -> migrate -> start app -> verify.
# On a failed verification the previous APPLICATION images are restored automatically.
# Database migrations are NEVER reversed automatically (see docs/deployment/rollback-guide.md).
set -euo pipefail
. "$(dirname "$0")/common.sh"

BACKEND_IMAGE_NEW="${1:?backend image}"; EDGE_IMAGE_NEW="${2:?edge image}"
require_immutable "$BACKEND_IMAGE_NEW"; require_immutable "$EDGE_IMAGE_NEW"
mkdir -p "$RELEASES_DIR"
cd "$APP_DIR"

log "validating environment"
"$(dirname "$0")/validate-env.sh"

if [ -f "$RELEASES_DIR/current.env" ]; then
  cp "$RELEASES_DIR/current.env" "$RELEASES_DIR/previous.env"
  HAD_PREVIOUS=1
else
  HAD_PREVIOUS=0
fi

if [ "$HAD_PREVIOUS" = 1 ]; then
  log "pre-deployment backup"
  "$APP_DIR/scripts/backup/backup-db.sh"
fi

printf 'BACKEND_IMAGE=%s\nEDGE_IMAGE=%s\n' "$BACKEND_IMAGE_NEW" "$EDGE_IMAGE_NEW" > "$RELEASES_DIR/next.env"
load_release "$RELEASES_DIR/next.env"

log "pulling images"
compose pull backend worker beat nginx

log "starting data stores"
compose up -d postgres redis
wait_healthy postgres 120; wait_healthy redis 60

log "applying migrations (forward only)"
compose run --rm --no-deps backend python manage.py migrate --noinput

log "starting application"
compose up -d --remove-orphans backend worker beat nginx
wait_healthy backend 120

if "$(dirname "$0")/healthcheck.sh"; then
  mv "$RELEASES_DIR/next.env" "$RELEASES_DIR/current.env"
  log "deployment succeeded: $BACKEND_IMAGE_NEW"
  docker image prune -f --filter "until=720h" >/dev/null   # keep ~30 days of previous images
else
  log "verification FAILED"
  if [ "$HAD_PREVIOUS" = 1 ]; then
    log "restoring previous application images (database is NOT rolled back)"
    load_release "$RELEASES_DIR/previous.env"
    compose up -d --remove-orphans backend worker beat nginx
    wait_healthy backend 120
  fi
  rm -f "$RELEASES_DIR/next.env"
  exit 1
fi
