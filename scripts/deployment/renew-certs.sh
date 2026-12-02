#!/usr/bin/env bash
# Renew certificates (run twice daily from cron) and reload Nginx only when something changed.
set -euo pipefail
. "$(dirname "$0")/common.sh"
[ -f "$RELEASES_DIR/current.env" ] && load_release "$RELEASES_DIR/current.env"
cd "$APP_DIR"
out="$(compose --profile tools run --rm certbot renew --quiet 2>&1 || true)"
[ -z "$out" ] || log "$out"
compose exec -T nginx nginx -s reload
