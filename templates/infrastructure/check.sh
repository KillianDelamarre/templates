#!/usr/bin/env bash
# Checks everything without an account, and without creating anything. Run before committing.
set -euo pipefail
cd "$(dirname "$0")"
tofu fmt -check -recursive
tofu init -backend=false -input=false >/dev/null
tofu validate
tofu test
for script in deploy.sh backup.sh app/start.sh; do bash -n "$script"; done
if command -v docker >/dev/null; then
  settings="$(mktemp -d)"
  trap 'rm -rf "${settings:?}"' EXIT
  cp app/compose.yaml app/Caddyfile "$settings"
  sed 's/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=test/' app/.env.example > "$settings/.env"
  docker compose --project-directory "$settings" config --quiet
fi
echo "Everything looks right"
