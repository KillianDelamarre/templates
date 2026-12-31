#!/usr/bin/env bash
# Formatting, lint, types and tests. Run before committing.
set -euo pipefail
cd "$(dirname "$0")"
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest -q
