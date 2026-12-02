#!/usr/bin/env bash
# Baseline host hardening for the single EC2 instance (Ubuntu LTS). Idempotent.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }

apt-get update -y
apt-get install -y unattended-upgrades fail2ban chrony ufw awscli curl

# Automatic security updates.
dpkg-reconfigure -f noninteractive unattended-upgrades

# SSH is NOT the administration path (AWS Systems Manager is). Keep it key-only and root-less in case it is ever enabled.
install -d /etc/ssh/sshd_config.d
cat > /etc/ssh/sshd_config.d/99-hardening.conf <<'CONF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
X11Forwarding no
MaxAuthTries 3
CONF
systemctl reload ssh || true

# Host firewall in addition to the security group: only web traffic in.
ufw default deny incoming
ufw default allow outgoing
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# Kernel network hardening.
cat > /etc/sysctl.d/99-plastic.conf <<'CONF'
net.ipv4.conf.all.rp_filter = 1
net.ipv4.tcp_syncookies = 1
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
vm.swappiness = 10
vm.overcommit_memory = 1
CONF
sysctl --system >/dev/null

# Small swap file as an out-of-memory safety net on small instances.
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

systemctl enable --now fail2ban chrony
echo "host hardening complete"
