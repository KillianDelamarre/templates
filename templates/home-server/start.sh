#!/usr/bin/env bash
# Starts what COMPOSE_PROFILES in .env lists, and stops the rest. Run it after every change.
# sudo ./start.sh [--update]     --update also downloads new versions
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/host/lib.sh"
if on vpn && [ -z "$VPN_ADDRESS" ]; then echo "Set VPN_ADDRESS in .env first."; exit 1; fi

# Docker would create these as root, and then these programs couldn't write to them.
install -d -o "$PUID" -g "$PGID" "$APPS_DIR"/{media,media/config,media/cache,files,passwords,code}

if on dns && [ ! -f "$APPS_DIR/dns/conf/AdGuardHome.yaml" ]; then
  mkdir -p "$APPS_DIR/dns/conf"
  hash="$(docker run --rm caddy:2-alpine caddy hash-password --plaintext "$ADMIN_PASSWORD")"
  sed -e "s|__USER__|$ADMIN_USER|" -e "s|__PASSWORD_HASH__|$hash|" -e "s|__DOMAIN__|$DOMAIN|" \
    -e "s|__SERVER_IP__|$SERVER_IP|" host/dns.yaml > "$APPS_DIR/dns/conf/AdGuardHome.yaml"
fi
if on files && [ ! -f "$APPS_DIR/files/config.xml" ]; then
  docker compose run --rm -T syncthing generate --home /var/syncthing/config --no-port-probing \
    --gui-user "$ADMIN_USER" --gui-password - <<<"$ADMIN_PASSWORD" >/dev/null
fi

if [ "${1:-}" = --update ]; then docker compose pull; fi
wanted="$(docker compose config --services)"
for service in $(docker compose --profile '*' ps --all --services); do
  if ! grep -qx "$service" <<<"$wanted"; then docker compose --profile '*' rm --stop --force "$service"; fi
done
docker compose up --detach --remove-orphans
docker compose exec -T proxy caddy reload --config /etc/caddy/Caddyfile 2>/dev/null ||
  docker compose restart proxy

forgejo() { docker compose exec -T -u git forgejo forgejo "$@"; }
if on code; then
  for _ in {1..60}; do if forgejo admin user list >/dev/null 2>&1; then break; fi; sleep 1; done
  if ! grep -qw "$ADMIN_USER" < <(forgejo admin user list); then
    forgejo admin user create --admin --username "$ADMIN_USER" --password "$ADMIN_PASSWORD" \
      --email "$ADMIN_USER@$DOMAIN" --must-change-password=false
  fi
fi
if on code && on code-checks; then
  uuid="$(forgejo forgejo-cli actions register --name home --secret "$RUNNER_SECRET")"
  mkdir -p "$APPS_DIR/code-checks"
  new="$(sed -e "s|__UUID__|$uuid|" -e "s|__TOKEN__|$RUNNER_SECRET|" host/checks.yaml)"
  if [ "$new" != "$(cat "$APPS_DIR/code-checks/config.yaml" 2>/dev/null)" ]; then
    (umask 077 && echo "$new" > "$APPS_DIR/code-checks/config.yaml")
    docker compose restart forgejo-runner
  fi
fi

if [ "${1:-}" = --update ]; then docker image prune --force >/dev/null; fi
if [ "$SIGNUPS" = yes ]; then echo "! Anyone at home can still create an account. Later, set SIGNUPS=no in .env."; fi
echo "Started. Open http://$DOMAIN"
