#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "polars>=2.2",
#   "fastexcel>=0.12",
#   "xlsxwriter>=3.2",
#   "psycopg[binary]>=3.3",
# ]
# ///
"""Load a file into Postgres, or save a table or query to a file.

uv run scripts/postgres.py load orders.csv orders
uv run scripts/postgres.py export orders orders.parquet
uv run scripts/postgres.py export "select * from orders where amount > 100" big.csv

Connects to --db, or to DATABASE_URL.
"""

import argparse
import json
import os
import re
from pathlib import Path

import polars as pl
import psycopg
from psycopg import sql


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


def column_type(kind: pl.DataType) -> str:
    if kind.is_integer():
        return "bigint"
    if kind.is_float():
        return "double precision"
    if kind.is_decimal():
        return "numeric"
    if kind == pl.Boolean:
        return "boolean"
    if kind == pl.Date:
        return "date"
    if kind == pl.Datetime:
        return "timestamptz" if kind.time_zone else "timestamp"
    return "text"


def load(db: psycopg.Connection, data: pl.DataFrame, table: str, mode: str | None) -> None:
    """All or nothing: if any row fails, the database is left as it was."""
    data = data.with_columns(
        pl.Series(
            c,
            [None if v is None else json.dumps(v, default=str) for v in data[c].to_list()],
            pl.String,
        )
        for c, t in data.schema.items()
        if t.is_nested()
    )
    name = sql.Identifier(*table.split("."))
    exists = db.execute("select to_regclass(%s)", [name.as_string(db)]).fetchone()[0]
    if exists and mode is None:
        raise SystemExit(
            f"{table} already exists. Add --append to add rows, or --replace to drop it first."
        )
    if exists and mode == "replace":
        db.execute(sql.SQL("drop table {}").format(name))
    if not exists or mode == "replace":
        columns = sql.SQL(", ").join(
            sql.SQL("{} " + column_type(t)).format(sql.Identifier(c))
            for c, t in data.schema.items()
        )
        db.execute(sql.SQL("create table {} ({})").format(name, columns))
    names = sql.SQL(", ").join(map(sql.Identifier, data.columns))
    with (
        db.cursor() as cursor,
        cursor.copy(sql.SQL("copy {} ({}) from stdin").format(name, names)) as copy,
    ):
        for row in data.iter_rows():
            copy.write_row(row)
    print(f"Loaded {data.height:,} rows into {table}")


def export(db: psycopg.Connection, source: str) -> pl.DataFrame:
    db.read_only = True
    if re.fullmatch(r"\w+(\.\w+)?", source):
        query = sql.SQL("select * from {}").format(sql.Identifier(*source.split(".")))
    else:
        query = sql.SQL(source)
    cursor = db.execute(query)
    if cursor.description is None:
        raise SystemExit("That query doesn't return any rows")
    names = [column.name for column in cursor.description]
    return pl.DataFrame(cursor.fetchall(), schema=names, orient="row", infer_schema_length=None)


def main() -> None:
    connection = argparse.ArgumentParser(add_help=False)
    connection.add_argument(
        "--db", default=os.environ.get("DATABASE_URL"), help="Defaults to DATABASE_URL"
    )
    parser = argparse.ArgumentParser(description="Move data between files and Postgres")
    commands = parser.add_subparsers(dest="command", required=True)
    loading = commands.add_parser("load", parents=[connection])
    loading.add_argument("file", type=Path)
    loading.add_argument("table")
    mode = loading.add_mutually_exclusive_group()
    mode.add_argument("--append", dest="mode", action="store_const", const="append")
    mode.add_argument(
        "--replace",
        dest="mode",
        action="store_const",
        const="replace",
        help="Drops the table first",
    )
    exporting = commands.add_parser("export", parents=[connection])
    exporting.add_argument("source", help="A table name or a query")
    exporting.add_argument("file", type=Path)
    exporting.add_argument("--force", action="store_true", help="Replace the file if it exists")
    args = parser.parse_args()
    if not args.db:
        raise SystemExit("Set DATABASE_URL or pass --db postgresql://localhost/name")

    # SQLAlchemy-style addresses, as used by the api template, work too.
    address = re.sub(r"^postgresql\+\w+://", "postgresql://", args.db)
    try:
        with psycopg.connect(address) as db:
            if args.command == "load":
                load(db, read(args.file), args.table, args.mode)
                return
            data = export(db, args.source)
    except psycopg.Error as error:
        raise SystemExit(f"Postgres error: {error}") from error
    write(data, args.file, args.force)


if __name__ == "__main__":
    main()
