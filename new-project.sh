#!/usr/bin/env bash
# Start a new project from a template.
# Usage: ./new-project.sh <template> <project-name> [folder]
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"

usage() {
  echo "Usage: ./new-project.sh <template> <project-name> [folder]"
  echo "Templates: $(cd "$root/templates" && echo *)"
  exit 1
}

[ $# -ge 2 ] || usage
template="$1" name="$2"
source="$root/templates/$template"
target="${3:-$(dirname "$root")/$name}"

[[ "$template" =~ ^[a-z0-9-]+$ && -d "$source" ]] || { echo "No template called '$template'."; usage; }
[[ "$name" =~ ^[a-z][a-z0-9]*(-[a-z0-9]+)*$ ]] || { echo "Use lowercase letters and numbers for the name, with single dashes between words."; exit 1; }
[ ! -e "$target" ] || { echo "$target already exists."; exit 1; }
if [ -f "$source/pyproject.toml" ] && ! command -v uv >/dev/null; then
  echo "This template needs uv. Install it with: brew install uv"
  exit 1
fi

if [ -f "$source/Cargo.toml" -o -f "$source/src-tauri/Cargo.toml" ] && ! command -v cargo >/dev/null; then
  echo "This template needs Rust. Install it from https://rustup.rs"
  exit 1
fi

# A project can't have the same name as a package it uses.
if grep -qsE "^name = \"$name\"$" "$source/uv.lock" "$source/Cargo.lock" "$source/src-tauri/Cargo.lock" && [ "$name" != "$template" ] ||
  grep -qsF "\"node_modules/$name\":" "$source/package-lock.json"; then
  echo "'$name' is the name of a package this template uses. Choose another name."
  exit 1
fi

if [ "$template" = python-library ] && ! uv run --no-project python -c \
  "import keyword, sys; n = sys.argv[1]; sys.exit(n in sys.stdlib_module_names or keyword.iskeyword(n))" "${name//-/_}"; then
  echo "'$name' is part of Python itself, so it couldn't be imported. Choose another name."
  exit 1
fi

# If anything below fails, don't leave a half-made project behind.
trap 'cd "$root"; rm -rf "$target"; echo "Failed, so $target was removed."' ERR

# Copy only what git would track, which leaves out secrets, installed packages and local data.
mkdir -p "$target"
git -C "$source" ls-files --cached --others --exclude-standard |
  while IFS= read -r file; do if [ -e "$source/$file" ]; then echo "$file"; fi; done |
  rsync -a --files-from=- "$source/" "$target/"
cd "$target"

# my-idea -> My Idea
title="$(echo "$name" | awk -F- '{ for (i = 1; i <= NF; i++) $i = toupper(substr($i, 1, 1)) substr($i, 2) } 1')"
for file in README.md index.html .env.example src/config/site.ts app/config.py dashboard.py \
  wxt.config.ts src/entrypoints/popup/index.html src-tauri/tauri.conf.json app/.env.example proxy/site/index.html; do
  if [ -f "$file" ]; then perl -pi -e "s/My App/$title/g" "$file"; fi
done
if [ -f pyproject.toml ]; then
  if [ -f cli/__init__.py ]; then
    # The command-line tool is called by its name, so it appears in more places.
    perl -pi -e "s/cli-tool/$name/g" pyproject.toml cli/__init__.py README.md
  else
    perl -pi -e "s/^name = \"$template\"/name = \"$name\"/" pyproject.toml
  fi
  if [ -f install.sh ]; then perl -pi -e "s/my-app/$name/g" README.md; fi
  if [ -d src/python_library ]; then
    # People import a library by its name, so it appears everywhere: my-lib, and my_lib in Python.
    module="${name//-/_}"
    git -C "$source" ls-files --cached --others --exclude-standard | grep -v '^uv.lock$' |
      xargs perl -pi -e "s/python-library/$name/g; s/python_library/$module/g"
    mv src/python_library "src/$module"
  fi
  uv sync
elif [ -f Cargo.toml ]; then
  perl -pi -e "s/$template/$name/g" Cargo.toml Cargo.lock README.md AGENTS.md src/main.rs
  cargo fetch
elif [ -f main.tf ]; then
  perl -pi -e "s/my-app/$name/g" variables.tf terraform.tfvars.example app/.env.example
elif [ -f package.json ]; then
  npm pkg set name="$name"
  for file in wxt.config.ts src-tauri/Cargo.toml src-tauri/Cargo.lock src-tauri/tauri.conf.json; do
    if [ -f "$file" ]; then perl -pi -e "s/$template/$name/g" "$file"; fi
  done
  npm install --no-audit --no-fund
fi
git init -q -b main

echo
echo "Created $target"
echo "Next: open it and follow README.md."
