#!/usr/bin/env bash
# Looks for trouble every 15 minutes, and sends an alert when something changes.
# sudo ./health.sh           now
# sudo ./health.sh --test    sends a test alert
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/host/lib.sh"
if [ "${1:-}" = --test ]; then notify "This is a test. Alerts work."; exit; fi

problems() {
  df --output=pcent,target -x tmpfs -x devtmpfs -x overlay -x efivarfs | tail -n +2 | sort -u |
    while read -r used where; do if [ "${used%\%}" -ge 90 ]; then echo "The disk at $where is over 90% full."; fi; done
  if command -v zpool >/dev/null && ! grep -qE 'all pools are healthy|no pools' < <(zpool status -x); then
    echo "A disk in the storage has a problem. See: zpool status"
  fi
  for disk in $(lsblk --nodeps --noheadings --output NAME,TYPE | awk '$2 == "disk" { print $1 }'); do
    if grep -q FAILED < <(smartctl --health "/dev/$disk"); then echo "The disk $disk says it's about to fail. Replace it."; fi
  done
  running="$(docker compose ps --services --status running)" || { echo "Docker isn't working."; return; }
  # During a backup, services are off for a moment.
  if flock -n /run/home-backup.lock true; then
    for service in $(docker compose config --services); do
      grep -qx "$service" <<<"$running" || echo "$service isn't running."
    done
  fi
  docker compose ps --format '{{.Service}} {{.Health}}' | awk '$2 == "unhealthy" { print $1 " has a problem." }'
  last="$(cat "$APPS_DIR/.last-backup" 2>/dev/null || echo 0)"
  if [ $(($(date +%s) - last)) -gt 180000 ]; then echo "There is no backup from the last 2 days."; fi
  if [ -f /run/reboot-required ]; then echo "Restart the server to finish its security updates."; fi
}

now="$(problems)"
seen=/var/lib/home-health
before="$(cat "$seen" 2>/dev/null || true)"
if [ "$now" != "$before" ]; then
  notify "${now:-All problems are solved.}"
  echo "$now" > "$seen"
else
  echo "${now:-Everything looks fine.}"
fi
