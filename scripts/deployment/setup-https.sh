#!/usr/bin/env bash
# Obtain a Let's Encrypt certificate (HTTP-01 webroot) and enable HTTPS.
# Prerequisites: DNS A record for PUBLIC_HOST points at this instance; ports 80/443 open in the security group.
# Usage: setup-https.sh <admin-email>        (use LETSENCRYPT_STAGING=1 to test against staging)
set -euo pipefail
. "$(dirname "$0")/common.sh"
EMAIL="${1:?admin email for expiry notices}"
set -a; . "${APP_DIR}/.env"; set +a
[ -f "$RELEASES_DIR/current.env" ] && load_release "$RELEASES_DIR/current.env"
cd "$APP_DIR"

staging=""; [ "${LETSENCRYPT_STAGING:-0}" = 1 ] && staging="--staging"
log "starting edge in HTTP bootstrap mode"
compose up -d nginx

log "requesting certificate for ${PUBLIC_HOST}"
compose --profile tools run --rm certbot certonly --webroot -w /var/www/certbot \
  -d "${PUBLIC_HOST}" --email "$EMAIL" --agree-tos --no-eff-email --non-interactive $staging

log "reloading edge with HTTPS configuration"
compose up -d --force-recreate nginx
log "done. Schedule renewal: scripts/deployment/renew-certs.sh via cron (see docs/deployment/aws-ec2-setup.md)"
