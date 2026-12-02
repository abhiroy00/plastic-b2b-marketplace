#!/usr/bin/env bash
# Shared helpers for deployment scripts. Sourced, not executed.
set -euo pipefail

APP_DIR="${APP_DIR:-/srv/plastic}"
RELEASES_DIR="${APP_DIR}/releases"
COMPOSE_FILE="${APP_DIR}/docker-compose.prod.yml"

log()  { printf '%s [%s] %s\n' "$(date -u +%FT%TZ)" "${0##*/}" "$*"; }
die()  { log "ERROR: $*" >&2; exit 1; }

compose() { docker compose -f "${COMPOSE_FILE}" --project-directory "${APP_DIR}" "$@"; }

load_release() {  # load_release <file>: export BACKEND_IMAGE / EDGE_IMAGE from a release file
  [ -f "$1" ] || die "release file not found: $1"
  set -a; . "$1"; set +a
}

# Immutable references only: tag-less digests or explicit version tags, never :latest.
require_immutable() {
  case "$1" in
    *:latest|"") die "image reference must be immutable (got '$1')";;
    *@sha256:*|*:v[0-9]*|*:sha-*) ;;
    *) die "image reference must use @sha256 digest, :vX.Y.Z or :sha-<commit> (got '$1')";;
  esac
}

wait_healthy() {  # wait_healthy <service> <timeout-seconds>
  local svc="$1" timeout="${2:-120}" waited=0 cid status
  cid="$(compose ps -q "$svc")"
  [ -n "$cid" ] || die "service $svc is not running"
  while [ "$waited" -lt "$timeout" ]; do
    status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$cid")"
    case "$status" in healthy|running) return 0;; esac
    sleep 3; waited=$((waited + 3))
  done
  die "service $svc not healthy after ${timeout}s (last status: ${status})"
}
