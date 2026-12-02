#!/usr/bin/env bash
# Fail fast if the server's .env is missing or unsafe. Prints variable NAMES only, never values.
set -euo pipefail
APP_DIR="${APP_DIR:-/srv/plastic}"
ENV_FILE="${APP_DIR}/.env"

[ -f "$ENV_FILE" ] || { echo "missing $ENV_FILE" >&2; exit 1; }
perm="$(stat -c '%a' "$ENV_FILE")"
[ "$perm" = "600" ] || { echo "$ENV_FILE must be mode 600 (is $perm)" >&2; exit 1; }

set -a; . "$ENV_FILE"; set +a
missing=0
for v in APP_ENV PUBLIC_HOST DJANGO_SECRET_KEY CSRF_TRUSTED_ORIGINS DB_PASSWORD; do
  if [ -z "${!v:-}" ]; then echo "missing required variable: $v" >&2; missing=1; fi
done
[ "${APP_ENV:-}" = "production" ] || { echo "APP_ENV must be 'production'" >&2; missing=1; }
[ "${#DJANGO_SECRET_KEY}" -ge 50 ] || { echo "DJANGO_SECRET_KEY must be 50+ characters" >&2; missing=1; }
case "${DJANGO_SECRET_KEY:-}" in insecure-*|change-me*|*'<'*) echo "DJANGO_SECRET_KEY looks like a placeholder" >&2; missing=1;; esac
case "${DB_PASSWORD:-}" in *'<'*|plastic_dev_only) echo "DB_PASSWORD looks like a placeholder" >&2; missing=1;; esac
case "${CSRF_TRUSTED_ORIGINS:-}" in https://*) ;; *) echo "CSRF_TRUSTED_ORIGINS must be https://" >&2; missing=1;; esac
[ "$missing" -eq 0 ] || exit 1
echo "environment OK"
