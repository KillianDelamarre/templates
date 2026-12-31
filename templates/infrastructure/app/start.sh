#!/usr/bin/env bash
# Runs on the server: starts the newest version, and checks that it stays up. deploy.sh calls it.
set -euo pipefail
cd "$(dirname "$0")"

failed() {
  echo "$1 Its last messages:"
  docker compose logs --no-log-prefix --tail 20 "${@:2}"
  echo "To go back to the version before, set TAG in app/.env to its commit and deploy again."
  exit 1
}

# One line for each service: its name, how often it was restarted, and whether it's restarting now.
restarts() {
  docker compose ps --all --quiet | xargs docker inspect --format \
    '{{index .Config.Labels "com.docker.compose.service"}} {{.RestartCount}} {{.State.Restarting}}' | sort
}

docker compose pull --quiet
docker compose up --detach --remove-orphans || failed "The app didn't start." migrate
before="$(restarts)"
docker compose restart caddy

for attempt in {1..30}; do
  if docker compose exec -T caddy sh -c 'nc -z -w 2 app "$APP_PORT"' </dev/null; then break; fi
  [ "$attempt" -lt 30 ] || failed "The app doesn't answer." app
  sleep 1
done
# Long enough for a program that crashes at the start to do so.
sleep 5
# Only new crashes count, not one that the database recovered from months ago.
crashed="$(comm -13 <(grep ' false$' <<<"$before") <(restarts) | head -1)"
if [ -n "$crashed" ]; then failed "'${crashed%% *}' keeps crashing." "${crashed%% *}"; fi
docker image prune --force >/dev/null
docker compose ps
