#!/usr/bin/env bash
# Verify the deployed stack through the public edge (Nginx), like a real client.
# Usage: healthcheck.sh [base-url]   (default: https://$PUBLIC_HOST)
set -euo pipefail
APP_DIR="${APP_DIR:-/srv/plastic}"
if [ -z "${1:-}" ]; then set -a; . "${APP_DIR}/.env"; set +a; fi
BASE="${1:-https://${PUBLIC_HOST}}"
fail=0

check() {  # check <name> <path> <expected-status>
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "${BASE}$2" || echo 000)"
  if [ "$code" = "$3" ]; then echo "PASS $1 ($code)"; else echo "FAIL $1 (expected $3, got $code)"; fail=1; fi
}

check "liveness"            /api/v1/health/  200
check "readiness"           /api/v1/ready/   200
check "SPA served"          /                200
check "metrics hidden"      /metrics         404
check "django admin hidden" /internal-admin/ 404
check "API docs need auth"  /api/v1/docs/    401
check "schema needs auth"   /api/v1/schema/  401
exit "$fail"
