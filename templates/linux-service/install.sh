#!/usr/bin/env bash
# Installs or updates the service on this Linux computer. Safe to re-run.
#   sudo ./install.sh              keeps it running all the time
#   sudo ./install.sh --schedule   runs it at the times in deploy/scheduled.timer
set -euo pipefail
cd "$(dirname "$0")"
name="$(sed -n 's/^name = "\([a-z0-9-]*\)"$/\1/p' pyproject.toml | head -1)"
[ -n "$name" ] || { echo "No name found in pyproject.toml."; exit 1; }
units="/etc/systemd/system"

case "${1:-}" in
  "") mode=always ;;
  --schedule) mode=scheduled ;;
  *) echo "Usage: sudo ./install.sh [--schedule]"; exit 1 ;;
esac
command -v systemctl >/dev/null || { echo "This needs Linux with systemd."; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }

# sudo often hides programs installed in your home folder, so look there too.
home="$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)"
uv="$(PATH="$PATH:$home/.local/bin:/usr/local/bin" command -v uv)" || {
  echo "Install uv first: https://docs.astral.sh/uv/getting-started/installation/"
  exit 1
}

# Never take over something that's already on this computer, such as a project called "cron".
if [ ! -e "/opt/$name/pyproject.toml" ]; then
  if [ -e "/opt/$name" ] || getent passwd "$name" >/dev/null ||
    systemctl cat "$name.service" >/dev/null 2>&1 || systemctl cat "$name.timer" >/dev/null 2>&1; then
    echo "This computer already uses the name '$name'. Choose another in pyproject.toml."
    exit 1
  fi
fi

# If a step fails before the restart below, the version that's already running carries on.
mkdir -p "/opt/$name"
rm -rf "/opt/${name:?}/service"
cp -R service pyproject.toml uv.lock .python-version "/opt/$name/"
(umask 022 && UV_PYTHON_INSTALL_DIR="/opt/$name/python" "$uv" sync --quiet \
  --project "/opt/$name" --frozen --no-dev --managed-python --compile-bytecode)
# The service runs as another user, which needs to read all of this.
chmod -R u=rwX,go=rX "/opt/$name"
[ -e "/etc/$name.env" ] || install -m 600 settings.env.example "/etc/$name.env"

if [ "$mode" = always ]; then
  systemctl disable --now "$name.timer" 2>/dev/null || true
  rm -f "/etc/systemd/system/${name:?}.timer"
else
  systemctl disable --now "$name.service" 2>/dev/null || true
  sed "s/__NAME__/$name/g" deploy/scheduled.timer > "$units/$name.timer"
fi
sed "s/__NAME__/$name/g" "deploy/$mode.service" > "$units/$name.service"
systemctl daemon-reload

if [ "$mode" = always ]; then
  systemctl enable --quiet "$name.service"
  systemctl restart "$name.service"
  echo "$name is running, and starts by itself when the computer does."
else
  systemctl enable --quiet "$name.timer"
  systemctl restart "$name.timer"
  echo "$name is scheduled. See when with: systemctl list-timers $name.timer"
  echo "Run it now with: sudo systemctl start $name"
fi
echo "Logs:      journalctl -u $name -f"
echo "Settings:  /etc/$name.env"
