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
import json
from pathlib import Path

import polars as pl


def read(path: Path, sheet: str | None = None) -> pl.DataFrame:
    kind = path.suffix.lower()
    if kind == ".parquet":
        return pl.read_parquet(path)
    if kind == ".json":
        return pl.read_json(path, infer_schema_length=None)
    if kind in (".ndjson", ".jsonl"):
        return pl.read_ndjson(path, infer_schema_length=None)
    if kind in (".xlsx", ".xls"):
        return pl.read_excel(path, sheet_name=sheet) if sheet else pl.read_excel(path)
    if kind in (".csv", ".tsv"):
        separator = "\t" if kind == ".tsv" else ","
        # Values like 00123 are codes, not numbers, so those columns stay text.
        raw = pl.read_csv(path, separator=separator, infer_schema=False)
        codes = [c for c in raw.columns if raw[c].str.contains(r"^0\d").any()]
        return pl.read_csv(
            path,
            separator=separator,
            try_parse_dates=True,
            infer_schema_length=None,
            schema_overrides=dict.fromkeys(codes, pl.String),
        )
    raise SystemExit(f"Can't read {path.name}: use csv, tsv, xlsx, json, ndjson or parquet")


def write(data: pl.DataFrame, path: Path, force: bool) -> None:
    if path.exists() and not force:
        raise SystemExit(f"{path} already exists. Add --force to replace it.")
    kind = path.suffix.lower()
    if kind in (".csv", ".tsv", ".xlsx"):
        # These formats can't hold lists or nested objects, so store them as JSON text.
        nested = [c for c, t in data.schema.items() if t.is_nested()]
        data = data.with_columns(
            pl.Series(
                c,
                [None if v is None else json.dumps(v, default=str) for v in data[c].to_list()],
                pl.String,
            )
            for c in nested
        )
    if kind == ".parquet":
        data.write_parquet(path)
    elif kind == ".json":
        data.write_json(path)
    elif kind in (".ndjson", ".jsonl"):
        data.write_ndjson(path)
    elif kind == ".xlsx":
        data.write_excel(path)
    elif kind in (".csv", ".tsv"):
        data.write_csv(path, separator="\t" if kind == ".tsv" else ",")
    else:
        raise SystemExit(f"Can't write {path.name}: use csv, tsv, xlsx, json, ndjson or parquet")
    print(f"Saved {data.height:,} rows to {path}")


def align(old: pl.DataFrame, new: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Gives shared columns the same type, so 1 in one file equals 1.0 in the other."""
    for name in set(old.columns) & set(new.columns):
        a, b = old.schema[name], new.schema[name]
        if a != b:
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
