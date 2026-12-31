#!/usr/bin/env bash
# Brings everything back from the newest backup, for a new disk or a new computer. On a new one, first run
# setup.sh, then set BACKUP_TO, RESTIC_PASSWORD, APPS_DIR and STORAGE_DIR in .env to what they were.
# sudo ./restore.sh [place]
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/host/lib.sh"
place="${1:-${BACKUP_TO%% *}}"
restic --repo "$place" snapshots --host home latest
echo "This replaces the apps in $APPS_DIR and .env, and puts back photos and files as they were."
echo "Photos and files added since stay where they are."
read -r -p "Type yes to continue: " answer
[ "$answer" = yes ] || exit 1

docker compose --profile '*' down
restic --repo "$place" restore latest --host home --target /
copy="$STORAGE_DIR/.apps-copy"
if [ -n "$(ls -A "$APPS_DIR")" ]; then
  old="$APPS_DIR/before-restore-$(date +%Y%m%d-%H%M%S)"
  mkdir "$old"
  find "$APPS_DIR" -mindepth 1 -maxdepth 1 ! -name 'before-restore-*' -exec mv {} "$old/" \;
  echo "What was there is now in $old. Delete it once everything works."
fi
rsync -a --exclude=/env "$copy/" "$APPS_DIR/"
install -m 600 "$copy/env" .env
echo "Restored. If this computer has a new address, change SERVER_IP in .env. Then run: sudo ./start.sh"
