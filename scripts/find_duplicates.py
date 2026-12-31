#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""List files with identical contents, largest first. It never deletes anything.

uv run scripts/find_duplicates.py ~/Downloads
"""

import argparse
import hashlib
from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable
from pathlib import Path


def group(paths: Iterable[Path], by: Callable[[Path], Hashable]) -> list[list[Path]]:
    """Groups of two or more files that share a value. Unreadable files are skipped."""
    groups: dict[Hashable, list[Path]] = defaultdict(list)
    for path in paths:
        try:
            groups[by(path)].append(path)
        except OSError as error:
            print(f"Skipped {path}: {error.strerror}")
    return [paths for paths in groups.values() if len(paths) > 1]


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def readable(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1000:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000
    return f"{size:.1f} TB"


def main() -> None:
    parser = argparse.ArgumentParser(description="List files with identical contents")
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--min-size", type=int, default=1, help="Ignore files smaller than this many bytes"
    )
    args = parser.parse_args()
    if not args.folder.is_dir():
        raise SystemExit(f"{args.folder} isn't a folder")

    # Links to the same file take no extra space, so only one of them counts.
    files = {}
    for path in sorted(args.folder.rglob("*")):
        if (
            path.is_file()
            and not path.is_symlink()
            and (info := path.stat()).st_size >= args.min_size
        ):
            files.setdefault((info.st_dev, info.st_ino), path)

    # Only files of the same size can match, so most are never opened.
    same_size = group(files.values(), lambda path: path.stat().st_size)
    matches = [found for paths in same_size for found in group(paths, digest)]
    matches.sort(key=lambda paths: -paths[0].stat().st_size * (len(paths) - 1))
    wasted = 0
    for paths in matches:
        size = paths[0].stat().st_size
        wasted += size * (len(paths) - 1)
        print(f"{readable(size)} x {len(paths)}")
        for path in paths:
            print(f"  {path}")
    print(f"{len(matches)} groups of duplicates, {readable(wasted)} could be freed")


if __name__ == "__main__":
    main()
