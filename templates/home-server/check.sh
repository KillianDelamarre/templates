#!/usr/bin/env bash
# Checks the scripts and settings without starting any service. Needs Docker. Run before committing.
set -euo pipefail
cd "$(dirname "$0")"
docker run --rm -v "$PWD:/mnt:ro" koalaman/shellcheck:stable --external-sources --source-path=/mnt --shell=bash \
  setup.sh start.sh backup.sh restore.sh restic.sh health.sh check.sh test.sh host/lib.sh

settings="$(mktemp)"
trap 'rm -f "$settings"' EXIT
sed -e 's/generate-ip/192.168.1.10/' -e 's/generate-.*/1000/' .env.example > "$settings"
for gpu in none intel nvidia amd; do
  GPU=$gpu docker compose --env-file "$settings" --profile '*' config --quiet
done
docker run --rm -v "$PWD/proxy:/etc/caddy:ro" -e DOMAIN=home.arpa -e SERVER_IP=192.168.1.10 -e AI_KEY=x -e OLLAMA_URL=http://ollama:11434 \
  caddy:2-alpine sh -c 'caddy validate --config /etc/caddy/Caddyfile >/dev/null 2>/tmp/e && caddy fmt --diff /etc/caddy/Caddyfile >/dev/null || { cat /tmp/e; exit 1; }'
echo "Everything looks right"
