#!/usr/bin/env bash
# Formatting, lint and tests. Run before committing.
set -euo pipefail
cd "$(dirname "$0")"
cargo fmt --check
cargo clippy --quiet --locked --all-targets -- -D warnings
cargo test --locked --quiet
