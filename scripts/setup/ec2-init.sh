#!/usr/bin/env bash
# One-time initialisation of a fresh Ubuntu LTS EC2 instance. Run as root (e.g. via SSM Session Manager).
# Usage: ec2-init.sh <git-or-artifact-source-dir>     (copies compose files, scripts and monitoring config)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }
SRC="${1:?source directory containing the repository checkout}"
APP_DIR=/srv/plastic
DATA_DEV="${DATA_DEVICE:-}"   # optional dedicated EBS data volume, e.g. /dev/nvme1n1

"$SRC/scripts/setup/harden-host.sh"
"$SRC/scripts/setup/install-docker.sh"

if [ -n "$DATA_DEV" ] && ! mountpoint -q "$APP_DIR/data"; then
  mkdir -p "$APP_DIR/data"
  blkid "$DATA_DEV" >/dev/null 2>&1 || mkfs.ext4 -L plastic-data "$DATA_DEV"
  grep -q 'plastic-data' /etc/fstab || echo 'LABEL=plastic-data /srv/plastic/data ext4 defaults,nofail 0 2' >> /etc/fstab
  mount -a
fi

install -d -m 755 "$APP_DIR" "$APP_DIR/releases" "$APP_DIR/backups" "$APP_DIR/scripts"
install -d -m 700 "$APP_DIR/data/postgres" "$APP_DIR/data/redis"
chown 999:999 "$APP_DIR/data/postgres"   # postgres:16-alpine runs as uid 999
chown 999:1000 "$APP_DIR/data/redis" 2>/dev/null || true   # redis:7-alpine uid 999

cp -r "$SRC/scripts/." "$APP_DIR/scripts/"
cp "$SRC/docker-compose.prod.yml" "$APP_DIR/"
cp -r "$SRC/infrastructure" "$APP_DIR/"
chmod +x "$APP_DIR"/scripts/*/*.sh

if [ ! -f "$APP_DIR/.env" ]; then
  install -m 600 "$SRC/.env.production.example" "$APP_DIR/.env"
  echo "Created $APP_DIR/.env from the template. EDIT IT with real values before deploying."
fi

# Daily backups and certificate renewal.
cat > /etc/cron.d/plastic <<'CRON'
17 2 * * * root /srv/plastic/scripts/backup/backup-db.sh >> /var/log/plastic-backup.log 2>&1
37 2 * * * root /srv/plastic/scripts/backup/backup-media.sh >> /var/log/plastic-backup.log 2>&1
23 3,15 * * * root /srv/plastic/scripts/deployment/renew-certs.sh >> /var/log/plastic-certs.log 2>&1
CRON
chmod 644 /etc/cron.d/plastic
echo "EC2 initialisation complete. Next: edit $APP_DIR/.env, then run the deploy workflow."
