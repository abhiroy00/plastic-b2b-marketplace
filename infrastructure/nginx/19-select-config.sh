#!/bin/sh
# Pick the Nginx site template: HTTPS once a Let's Encrypt certificate exists,
# otherwise an HTTP-only bootstrap that serves the ACME challenge and redirects.
set -eu
: "${SERVER_NAME:?SERVER_NAME must be set}"

mkdir -p /etc/nginx/templates
if [ -f "/etc/letsencrypt/live/${SERVER_NAME}/fullchain.pem" ]; then
  echo "19-select-config: certificate found, using HTTPS configuration"
  cp /etc/nginx/templates-available/https.conf.template /etc/nginx/templates/default.conf.template
else
  echo "19-select-config: no certificate yet, using HTTP bootstrap configuration"
  cp /etc/nginx/templates-available/http-bootstrap.conf.template /etc/nginx/templates/default.conf.template
fi
