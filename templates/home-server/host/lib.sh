# Shared by the scripts. Loads .env, and must run as root because .env is private.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit
[ "$(id -u)" = 0 ] || { echo "Run this with sudo."; exit 1; }
[ -f .env ] || { echo "Run setup.sh first."; exit 1; }
set -a
# shellcheck disable=SC1091
. ./.env
set +a

on() { [[ ",$COMPOSE_PROFILES," == *",$1,"* ]]; }

notify() {
  echo "$1"
  [ -z "${ALERT_URL:-}" ] || curl -fsS --max-time 20 -d "Home server: $1" "$ALERT_URL" >/dev/null ||
    echo "The alert couldn't be sent."
}
