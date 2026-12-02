#!/usr/bin/env bash
# Runs on the instance (via SSM) after the deploy bundle is extracted.
# Usage: remote-entry.sh <backend-image> <edge-image> <ghcr-owner>
# The GHCR read token lives in SSM Parameter Store (SecureString /plastic/ghcr_read_token), not in the workflow.
set -euo pipefail
BACKEND="${1:?}"; EDGE="${2:?}"; OWNER="${3:?}"
REGION="$(curl -s -H "X-aws-ec2-metadata-token: $(curl -s -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' http://169.254.169.254/latest/api/token)" http://169.254.169.254/latest/meta-data/placement/region)"

TOKEN="$(aws ssm get-parameter --region "$REGION" --name /plastic/ghcr_read_token --with-decryption --query Parameter.Value --output text)"
printf '%s' "$TOKEN" | docker login ghcr.io -u "$OWNER" --password-stdin >/dev/null
unset TOKEN

exec /srv/plastic/scripts/deployment/deploy.sh "$BACKEND" "$EDGE"
