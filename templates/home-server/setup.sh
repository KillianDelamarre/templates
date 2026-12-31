#!/usr/bin/env bash
# Prepares a computer with Debian 13: Docker, shared folders, firewall, updates, backups and alerts.
# Run it with sudo from your own account. Safe to run again, and needed after changing a folder in .env.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
user="${SUDO_USER:-root}"
[ "$(id -u)" = 0 ] && [ "$user" != root ] || { echo "Run it from your own account, with: sudo ./setup.sh"; exit 1; }
command -v apt-get >/dev/null || { echo "This needs Debian, or a system based on it."; exit 1; }

echo "Installing programs"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl docker-cli docker-compose docker.io iproute2 \
  openssh-server restic rsync samba smartmontools ufw unattended-upgrades >/dev/null

if [ ! -f .env ]; then
  (umask 077 && cp .env.example .env)
  ip="$(ip -4 route get 9.9.9.9 | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
  render="$(getent group render | cut -d: -f3 || true)"
  sed -i -e "s/generate-ip/$ip/" -e "s/generate-uid/$(id -u "$user")/" -e "s/generate-gid/$(id -g "$user")/" \
    -e "s/generate-render/${render:-105}/" .env
  while grep -q '=generate$' .env; do
    sed -i "0,/=generate\$/s//=$(od -An -N20 -tx1 /dev/urandom | tr -d ' \n')/" .env
  done
  echo "Created .env, with new passwords"
fi
. host/lib.sh

install -d -o "$user" -g "$(id -g "$user")" "$STORAGE_DIR"/{media,photos,files}
install -d "$APPS_DIR"

echo "Setting up shared folders"
sed -e "s|__STORAGE__|$STORAGE_DIR|" -e "s|__USER__|$user|" host/smb.conf > /etc/samba/smb.conf
systemctl enable --quiet smbd
systemctl restart smbd

echo "Setting up security"
# Only homes and VPNs use these addresses, so nothing on the internet can reach SSH or the shared folders.
# From home, Docker's services skip this firewall, so each is tied to SERVER_IP instead. From the VPN they don't,
# which is why their ports are here too.
ufw --force reset >/dev/null
ufw default deny incoming >/dev/null
for from in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 fd00::/8 fe80::/10; do
  ufw allow proto tcp from "$from" to any port 22,53,80,443,445,2222,22000 >/dev/null
  ufw allow proto udp from "$from" to any port 53 >/dev/null
done
ufw --force enable >/dev/null
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' \
  > /etc/apt/apt.conf.d/20auto-upgrades
home="$(getent passwd "$user" | cut -d: -f6)"
if [ -s "$home/.ssh/authorized_keys" ]; then
  printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' \
    > /etc/ssh/sshd_config.d/10-home.conf
  systemctl reload ssh
else
  echo "! SSH still accepts passwords. Add your key with ssh-copy-id, then run this again."
fi

# Without this, services could start before the disks and write to the wrong place.
install -d /etc/systemd/system/docker.service.d
printf '[Unit]\nAfter=zfs-mount.service\nRequiresMountsFor=%s %s\n' "$APPS_DIR" "$STORAGE_DIR" \
  > /etc/systemd/system/docker.service.d/home.conf
for unit in home-backup home-health; do
  sed "s|__DIR__|$PWD|" "host/$unit.service" > "/etc/systemd/system/$unit.service"
  cp "host/$unit.timer" /etc/systemd/system/
done
systemctl daemon-reload
systemctl enable --quiet --now docker home-backup.timer home-health.timer

if ! grep -q "^$user:" < <(pdbedit -L 2>/dev/null); then
  if [ -t 0 ]; then
    echo "Choose a password for the shared folders:"
    smbpasswd -a "$user"
  else
    echo "! Choose a password for the shared folders with: sudo smbpasswd -a $user"
  fi
fi
echo "Ready. Look through .env (sudo nano .env), then run: sudo ./start.sh"
