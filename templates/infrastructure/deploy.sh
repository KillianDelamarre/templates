#!/usr/bin/env bash
# Puts the app on the server, or updates it. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
[ -f app/.env ] || { echo "First copy app/.env.example to app/.env and fill it in."; exit 1; }
server="root@${SERVER:-$(tofu output -raw ip)}"

echo "Waiting for the server to finish its own setup"
ssh -o StrictHostKeyChecking=accept-new "$server" 'cloud-init status --wait >/dev/null || true; docker compose version'
ssh "$server" 'umask 077 && mkdir -p /opt/app'
scp -pq app/compose.yaml app/Caddyfile app/.env "$server:/opt/app/"
ssh "$server" 'cd /opt/app && chmod 600 .env && chmod 644 Caddyfile &&
  docker compose pull --quiet &&
  docker compose up --detach --remove-orphans &&
  docker compose restart caddy &&
  docker image prune --force >/dev/null &&
  docker compose ps'
echo "Done. Logs: ssh $server 'cd /opt/app && docker compose logs -f'"
