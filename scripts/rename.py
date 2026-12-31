#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Rename many files at once. Shows a preview until you add --apply.

uv run scripts/rename.py ~/Photos "IMG_(\\d+)" "holiday-\\1"
uv run scripts/rename.py . " " "-" --files "*.pdf" --apply

The pattern is a regular expression, and \\1 is the first group in it. Subfolders are left alone.
"""

import argparse
import re
import uuid
from collections import Counter
from pathlib import Path


def plan(folder: Path, pattern: str, replacement: str, files: str) -> dict[Path, Path]:
    """Maps each file to its new path. Stops if any two files would end up with the same name."""
    names = [path for path in sorted(folder.glob(files)) if path.is_file()]
    try:
        moves = {path: re.sub(pattern, replacement, path.name) for path in names}
    except re.error as error:
        raise SystemExit(f"Invalid pattern: {error}") from error
    moves = {path: name for path, name in moves.items() if name != path.name}
    if bad := [name for name in moves.values() if not name or name in (".", "..") or "/" in name]:
        raise SystemExit(f"Not a valid file name: {bad[0]!r}")

    # Compare in lowercase, because macOS and Windows treat a.txt and A.txt as the same file.
    staying = [path.name for path in folder.iterdir() if path not in moves]
    counts = Counter(name.lower() for name in [*staying, *moves.values()])
    if clashes := sorted({name for name in moves.values() if counts[name.lower()] > 1}):
        raise SystemExit(
            f"Several files would be called: {', '.join(clashes[:5])}. Nothing was renamed."
        )
    return {path: path.with_name(name) for path, name in moves.items()}


def apply(moves: dict[Path, Path]) -> None:
    """Goes through temporary names, so files can swap names without overwriting each other."""
    waiting = {
        path.with_name(f".rename-{uuid.uuid4().hex}"): (path, new) for path, new in moves.items()
    }
    done: list[tuple[Path, Path]] = []
    try:
        for temporary, (old, _) in waiting.items():
            old.rename(temporary)
            done.append((temporary, old))
        for temporary, (old, new) in waiting.items():
            temporary.rename(new)
            done.remove((temporary, old))
            done.append((new, old))
    except OSError as error:
        for current, old in reversed(done):
            current.rename(old)
        raise SystemExit(f"Failed, so every name was put back: {error}") from error


def main() -> None:
    parser = argparse.ArgumentParser(description="Rename many files at once")
    parser.add_argument("folder", type=Path)
    parser.add_argument("pattern", help="Regular expression to find")
    parser.add_argument("replacement")
    parser.add_argument("--files", default="*", help="Which files, such as '*.jpg'")
    parser.add_argument(
        "--apply", action="store_true", help="Rename them. Without this, only a preview is shown."
    )
    args = parser.parse_args()
    if not args.folder.is_dir():
        raise SystemExit(f"{args.folder} isn't a folder")

    moves = plan(args.folder, args.pattern, args.replacement, args.files)
    for old, new in moves.items():
        print(f"{old.name} -> {new.name}")
    if not moves:
        print("No names would change")
    elif args.apply:
        apply(moves)
        print(f"Renamed {len(moves)} files")
    else:
        print(f"{len(moves)} files would be renamed. Add --apply to do it.")


if __name__ == "__main__":
    main()
