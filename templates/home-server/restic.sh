#!/usr/bin/env bash
# Runs restic, the backup program, on the first place in BACKUP_TO.
# sudo ./restic.sh snapshots
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/host/lib.sh"
exec restic --repo "${BACKUP_TO%% *}" "$@"
