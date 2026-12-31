#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "polars>=2.2",
#   "fastexcel>=0.12",
#   "xlsxwriter>=3.2",
# ]
# ///
"""Compare two versions of a dataset: rows added, removed and changed.

uv run scripts/compare.py old.csv new.csv --key order_id [--out changes.csv]

Exits with 1 when there are differences, like `diff`.
"""

import argparse
from pathlib import Path

import polars as pl

from files import nested_to_text, read, write


def whole_as_text(name: str) -> pl.Expr:
    """Numbers as text, with 1.0 written as 1."""
    number = pl.col(name)
    whole = pl.when(number == number.round(0)).then(number.cast(pl.Int64, strict=False))
    return pl.coalesce(whole.cast(pl.String), number.cast(pl.String)).alias(name)


def align(old: pl.DataFrame, new: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Gives shared columns the same type, so 1 in one file equals 1.0 in the other."""
    old, new = nested_to_text(old), nested_to_text(new)
    for name in set(old.columns) & set(new.columns):
        a, b = old.schema[name], new.schema[name]
        if (a.is_integer() and b.is_float()) or (a.is_float() and b.is_integer()):
            # Compared as text, because long whole numbers don't fit in a decimal exactly.
            old, new = (d.with_columns(whole_as_text(name)) for d in (old, new))
        elif a != b:
            kind = pl.Float64 if a.is_numeric() and b.is_numeric() else pl.String
            old, new = (d.with_columns(pl.col(name).cast(kind)) for d in (old, new))
    return old, new


def changes(old: pl.DataFrame, new: pl.DataFrame, key: list[str]) -> pl.DataFrame:
    """One row per changed value: the key, the column, and the value before and after."""
    both = old.join(new, on=key, how="inner", suffix="__new")
    parts = []
    for name in [c for c in old.columns if c in new.columns and c not in key]:
        before, after = pl.col(name), pl.col(f"{name}__new")
        parts.append(
            both.filter(before.ne_missing(after)).select(
                *key,
                pl.lit(name).alias("column"),
                before.cast(pl.String).alias("before"),
                after.cast(pl.String).alias("after"),
            )
        )
    return pl.concat(parts).sort(key) if parts else pl.DataFrame()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two versions of a dataset")
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument(
        "--key", required=True, help="Column that identifies a row. Separate several with commas."
    )
    parser.add_argument("--out", type=Path, help="Save the changed values to a file")
    parser.add_argument("--force", action="store_true", help="Replace the output if it exists")
    args = parser.parse_args()
    key = args.key.split(",")

    old, new = align(read(args.old), read(args.new))
    for path, data in ((args.old, old), (args.new, new)):
        if missing := [k for k in key if k not in data.columns]:
            raise SystemExit(f"{path} has no column {', '.join(missing)}")
        if data.select(key).is_duplicated().any() or sum(data.select(key).null_count().row(0)):
            raise SystemExit(
                f"{args.key} doesn't identify each row in {path}: some are repeated or missing"
            )

    added, removed = new.join(old, on=key, how="anti"), old.join(new, on=key, how="anti")
    changed = changes(old, new, key)
    rows_changed = changed.select(key).n_unique() if changed.height else 0
    new_columns = [c for c in new.columns if c not in old.columns]
    lost_columns = [c for c in old.columns if c not in new.columns]

    print(f"Rows: {added.height:,} added, {removed.height:,} removed, {rows_changed:,} changed")
    if new_columns:
        print(f"New columns: {', '.join(new_columns)}")
    if lost_columns:
        print(f"Removed columns: {', '.join(lost_columns)}")
    for title, data in (("Added", added), ("Removed", removed), ("Changed", changed)):
        if data.height:
            print(f"\n{title} (first 10)")
            with pl.Config(tbl_rows=10, tbl_cols=-1, tbl_hide_dataframe_shape=True):
                print(data.head(10))
    if args.out:
        write(changed, args.out, args.force)
    raise SystemExit(
        bool(added.height or removed.height or rows_changed or new_columns or lost_columns)
    )


if __name__ == "__main__":
    main()
