#!/usr/bin/env bash
# Puts the app on the server, or updates it. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
[ -f app/.env ] || { echo "First copy app/.env.example to app/.env and fill it in."; exit 1; }
server="root@${SERVER:-$(tofu output -raw ip)}"

connect() { ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=5 "$server" "$@"; }

echo "Waiting for the server to be ready. The first time, this takes a few minutes"
for _ in {1..20}; do
  if connect true 2>/dev/null; then break; fi
  sleep 5
done
connect 'cloud-init status --wait >/dev/null || true; docker compose version && umask 077 && mkdir -p /opt/app'
scp -pq app/compose.yaml app/Caddyfile app/.env app/start.sh "$server:/opt/app/"
connect 'chmod 600 /opt/app/.env && chmod 644 /opt/app/Caddyfile && bash /opt/app/start.sh'
echo "Done. Logs: ssh $server 'cd /opt/app && docker compose logs -f'"
