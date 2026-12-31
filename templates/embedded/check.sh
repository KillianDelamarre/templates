#!/usr/bin/env bash
# Tests the logic on this computer, then builds for the board. Run before committing.
set -euo pipefail
cd "$(dirname "$0")"
uv run pio test -e native
uv run pio run --silent -e esp32
echo "Built for the board"
