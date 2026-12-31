#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "polars>=2.2",
#   "fastexcel>=0.12",
#   "xlsxwriter>=3.2",
#   "duckdb>=2.0",
#   "pyarrow>=26",
# ]
# ///
"""Run SQL on data files. Each file is a table named after it.

uv run scripts/sql.py "select country, sum(amount) from orders group by all" orders.csv
uv run scripts/sql.py "select * from orders join customers using (customer_id)" orders.csv customers.xlsx --out joined.parquet
"""

import argparse
import json
from pathlib import Path

import duckdb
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
    parser = argparse.ArgumentParser(description="Run SQL on data files")
    parser.add_argument("query")
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, help="Save the result instead of printing it")
    parser.add_argument("--force", action="store_true", help="Replace the output if it exists")
    args = parser.parse_args()
    if len({path.stem for path in args.files}) < len(args.files):
        raise SystemExit("Two files have the same name, so their tables would clash. Rename one.")

    with duckdb.connect() as db:
        for path in args.files:
            db.register(path.stem, read(path))
        try:
            result = db.sql(args.query)
        except duckdb.Error as error:
            raise SystemExit(str(error)) from error
        data = result.pl() if result else pl.DataFrame()

    if args.out:
        write(data, args.out, args.force)
    else:
        with pl.Config(tbl_rows=50, tbl_cols=-1, fmt_str_lengths=60):
            print(data)


if __name__ == "__main__":
    main()
