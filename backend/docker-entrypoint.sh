#!/bin/sh
# Container entrypoint. Migrations are NOT run here: they are a controlled deployment
# step (scripts/deployment/deploy.sh) so that several containers never race on them.
set -eu

if [ "${RUN_COLLECTSTATIC:-0}" = "1" ]; then
  python manage.py collectstatic --noinput
fi

exec "$@"
