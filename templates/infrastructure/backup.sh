#!/usr/bin/env bash
# Saves a copy of the database on this computer. Hetzner's daily backups stay in the same account, so
# keep one somewhere else too.
set -euo pipefail
cd "$(dirname "$0")"
server="root@${SERVER:-$(tofu output -raw ip)}"
mkdir -p backups
file="backups/$(date -u +%Y%m%d-%H%M%S).dump"
trap 'rm -f "${file:?}.part"' EXIT
umask 077
ssh "$server" 'cd /opt/app && docker compose exec -T db pg_dump -U postgres --format=custom postgres' > "$file.part"
[ -s "$file.part" ] || { echo "The backup is empty."; exit 1; }
mv "$file.part" "$file"
echo "Saved $file"
