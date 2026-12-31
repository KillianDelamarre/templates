#!/usr/bin/env bash
# Removes the service. Keeps its settings and saved data, unless you add --delete-data.
set -euo pipefail
cd "$(dirname "$0")"
name="$(sed -n 's/^name = "\([a-z0-9-]*\)"$/\1/p' pyproject.toml | head -1)"
[ -n "$name" ] || { echo "No name found in pyproject.toml."; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }

if [ ! -e "/opt/$name/pyproject.toml" ] && systemctl cat "$name.service" >/dev/null 2>&1; then
  echo "'$name' on this computer is a different service, so nothing was removed."
  exit 1
fi

# ${name:?} stops the script if the name is ever empty, instead of deleting the wrong folder.
systemctl disable --now "$name.timer" 2>/dev/null || true
systemctl disable --now "$name.service" 2>/dev/null || true
rm -f "/etc/systemd/system/${name:?}.service" "/etc/systemd/system/${name:?}.timer"
systemctl daemon-reload
rm -rf "/opt/${name:?}"
if [ "${1:-}" = --delete-data ]; then
  # systemd keeps the data in "private" and links to it. Without a link, it's another program's data.
  rm -f "/etc/${name:?}.env"
  if [ -L "/var/lib/${name:?}" ]; then
    rm -rf "/var/lib/${name:?}" "/var/lib/private/${name:?}"
  fi
  echo "Removed $name, its settings and its data."
else
  echo "Removed $name. Its settings (/etc/$name.env) and data (/var/lib/$name) are still there."
fi
