#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "polars>=2.2",
#   "fastexcel>=0.12",
#   "xlsxwriter>=3.2",
# ]
# ///
"""Convert a data file between CSV, TSV, Excel, JSON, NDJSON and Parquet.

uv run scripts/convert.py orders.xlsx orders.parquet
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a data file to another format")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sheet", help="Excel sheet to read. Defaults to the first.")
    parser.add_argument("--force", action="store_true", help="Replace the output if it exists")
    args = parser.parse_args()
    write(read(args.input, args.sheet), args.output, args.force)


if __name__ == "__main__":
    main()
