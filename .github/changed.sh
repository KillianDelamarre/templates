#!/usr/bin/env bash
# Prints which templates changed since a commit, as lists for the CI workflow.
# Without a usable commit (first push, or a run by hand), it lists everything.
set -euo pipefail
cd "$(dirname "$0")/.."
base="${1:-}"

if [ -n "$base" ] && git cat-file -e "$base^{commit}" 2>/dev/null; then
  files="$(git diff --name-only "$base...HEAD")"
else
  files="$(git ls-files)"
fi
# Changing the CI itself checks everything.
if grep -q '^\.github/' <<<"$files"; then files="$(git ls-files)"; fi

python=() web=() rust=() servers=()
for folder in templates/*/; do
  name="$(basename "$folder")"
  grep -q "^templates/$name/" <<<"$files" || continue
  if [ -f "$folder/pyproject.toml" ]; then python+=("\"$name\"")
  elif [ -f "$folder/Cargo.toml" ]; then rust+=("\"$name\"")
  elif [ -f "$folder/package.json" ]; then web+=("\"$name\"")
  else servers+=("\"$name\"")
  fi
done
join() { local IFS=,; echo "[$*]"; }
echo "python=$(join ${python[@]+"${python[@]}"})"
echo "web=$(join ${web[@]+"${web[@]}"})"
echo "rust=$(join ${rust[@]+"${rust[@]}"})"
echo "servers=$(join ${servers[@]+"${servers[@]}"})"
echo "scripts=$(grep -q '^scripts/' <<<"$files" && echo true || echo false)"
