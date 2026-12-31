#!/usr/bin/env bash
# Backs up apps, photos and files to every place in BACKUP_TO, encrypted. Runs every night at 3:00.
# sudo ./backup.sh           now
# sudo ./backup.sh --init    once for each new place
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/host/lib.sh"
exec 9>/run/home-backup.lock
flock -n 9 || { echo "A backup is already running."; exit 1; }

if [ "${1:-}" = --init ]; then
  for place in $BACKUP_TO; do
    restic --repo "$place" cat config >/dev/null 2>&1 || restic --repo "$place" init
  done
  exit
fi

copy="$STORAGE_DIR/.apps-copy" stopped=()
finish() {
  code=$?
  if [ ${#stopped[@]} -gt 0 ]; then docker compose start "${stopped[@]}" || notify "Services didn't start again after the backup."; fi
  [ $code = 0 ] || notify "The backup failed. See: journalctl -u home-backup"
}
trap finish EXIT

# Databases can only be copied safely while they're off. Copying first keeps that to a few seconds.
quick() {
  rsync -a --delete --exclude=/models --exclude=/media/cache --exclude=/photos/models \
    --exclude="/before-restore-*" "$APPS_DIR/" "$copy/"
}
mkdir -p "$copy" && chmod 700 "$copy"
quick || [ $? = 24 ] # 24: a file disappeared while copying, which the second copy puts right.
mapfile -t stopped < <(docker compose ps --services --status running | grep -vxE 'proxy|adguard|wg-easy|ollama|checks-docker' || true)
if [ ${#stopped[@]} -gt 0 ]; then docker compose stop "${stopped[@]}"; fi
quick
if [ ${#stopped[@]} -gt 0 ]; then docker compose start "${stopped[@]}"; stopped=(); fi
install -m 600 .env "$copy/env"

folders=("$copy" "$STORAGE_DIR/photos" "$STORAGE_DIR/files")
if [ "$BACKUP_MEDIA" = yes ]; then folders+=("$STORAGE_DIR/media"); fi
failed=()
for place in $BACKUP_TO; do
  # If a disk isn't plugged in, its folder is empty and this fails, instead of filling another disk.
  restic --repo "$place" backup --host home --quiet "${folders[@]}" &&
    restic --repo "$place" forget --host home --quiet --prune --keep-daily 7 --keep-weekly 5 --keep-monthly 12 &&
    restic --repo "$place" check --quiet --read-data-subset=2% || failed+=("$place")
done
if [ ${#failed[@]} -gt 0 ]; then echo "Failed: ${failed[*]}"; exit 1; fi
date +%s > "$APPS_DIR/.last-backup"
echo "Backed up to $BACKUP_TO"
