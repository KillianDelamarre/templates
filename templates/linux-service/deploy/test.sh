#!/usr/bin/env bash
# Installs the service for real, checks it, then removes it and its data. Used by the GitHub checks.
# It refuses to run where the service is already installed.
set -euo pipefail
cd "$(dirname "$0")/.."
name="$(sed -n 's/^name = "\([a-z0-9-]*\)"$/\1/p' pyproject.toml | head -1)"
for path in "/opt/$name" "/etc/$name.env" "/var/lib/$name"; do
  [ ! -e "$path" ] || { echo "$path already exists, and this test would delete it."; exit 1; }
done
echo "== refuses names that are already in use"
for taken in systemd-journald root; do
  copy="$(mktemp -d)"
  cp -R . "$copy"
  sed -i "s/^name = \"$name\"/name = \"$taken\"/" "$copy/pyproject.toml"
  answer="$(bash "$copy/install.sh" 2>&1 || true)"
  echo "$answer" | grep "already uses the name '$taken'"
  [ ! -e "/opt/$taken" ]
  rm -rf "${copy:?}"
done

trap 'echo "FAILED on line $LINENO"; journalctl -u "$name" --no-pager -n 30' ERR
pid() { systemctl show -p MainPID --value "$name"; }

./install.sh
sleep 2
systemctl is-active "$name"
systemctl is-enabled "$name"
journalctl -u "$name" --no-pager | grep "full"
user="$(ps -o user= -p "$(pid)")"
echo "Runs as: $user"
[ "$user" != root ]

echo "== restarts after a crash"
before="$(pid)"
kill -9 "$before"
sleep 8
systemctl is-active "$name"
[ "$(pid)" != "$before" ]

echo "== updating keeps settings, and stopping is quick"
echo "INTERVAL_SECONDS=30" >> "/etc/$name.env"
./install.sh
grep -q "^INTERVAL_SECONDS=30$" "/etc/$name.env"
SECONDS=0
systemctl stop "$name"
[ "$SECONDS" -lt 5 ]
journalctl -u "$name" --no-pager | grep "Stopped$" | tail -1

echo "== switching to a schedule"
./install.sh --schedule
systemctl is-active "$name.timer"
systemctl start "$name"
[ "$(systemctl show -p Result --value "$name")" = success ]

echo "== uninstalling"
./uninstall.sh --delete-data
for path in "/opt/$name" "/etc/$name.env" "/var/lib/$name" "/etc/systemd/system/$name.service"; do
  [ ! -e "$path" ]
done
echo "Everything works"
