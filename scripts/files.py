"""Reading and writing data files. Shared by the scripts next to it."""

import json
import re
from pathlib import Path

import polars as pl

KINDS = "csv, tsv, xlsx, json, ndjson or parquet"
# Excel keeps 15 digits and turns the rest into zeros.
EXCEL_MAX = 10**15 - 1


def read(path: Path, sheet: str | None = None) -> pl.DataFrame:
    if not path.is_file():
        raise SystemExit(f"There is no file called {path}")
    kind = path.suffix.lower()
    try:
        if kind == ".parquet":
            return pl.read_parquet(path)
        if kind == ".json":
            return pl.read_json(path, infer_schema_length=None)
        if kind in (".ndjson", ".jsonl"):
            return pl.read_ndjson(path, infer_schema_length=None)
        if kind in (".xlsx", ".xls"):
            return pl.read_excel(path, sheet_name=sheet) if sheet else pl.read_excel(path)
        if kind in (".csv", ".tsv"):
            return read_text(path)
    except pl.exceptions.PolarsError as error:
        raise SystemExit(f"Can't read {path}: {str(error).splitlines()[0]}") from error
    raise SystemExit(f"Can't read {path.name}: use {KINDS}")


def read_text(path: Path) -> pl.DataFrame:
    encoding = text_encoding(path)
    with path.open(encoding=encoding) as file:
        header = re.sub(r'"[^"]*"', "", file.readline())
    separator = "\t" if path.suffix.lower() == ".tsv" else max(",;\t|", key=header.count)
    options = {"separator": separator, "encoding": encoding}

    raw = pl.read_csv(path, infer_schema=False, **options)
    # Values like 00123 are codes, not numbers, so those columns stay text.
    codes = [c for c in raw.columns if raw[c].str.contains(r"^0\d").any()]
    # Files separated by semicolons often write 10.5 as 10,5. But 1,234 could also mean 1234, so if
    # that's all there is to go by, the column stays text.
    decimal = r"^-?(\d+,(\d{1,2}|\d{4,})|0,\d+)$"
    comma = separator != "," and any(raw[c].str.contains(decimal).any() for c in raw.columns)
    return pl.read_csv(
        path,
        try_parse_dates=True,
        infer_schema_length=None,
        schema_overrides=dict.fromkeys(codes, pl.String),
        decimal_comma=comma,
        **options,
    )


def text_encoding(path: Path) -> str:
    """UTF-8, or what older versions of Excel save."""
    with path.open("rb") as file:
        if file.read(2) in (b"\xff\xfe", b"\xfe\xff"):
            return "utf-16"
    try:
        with path.open(encoding="utf-8") as file:
            while file.read(1 << 20):
                pass
    except UnicodeDecodeError:
        return "cp1252"
    return "utf-8"


def nested_to_text(data: pl.DataFrame) -> pl.DataFrame:
    """Turns lists and nested objects into JSON text."""
    return data.with_columns(
        pl.Series(
            c,
            [None if v is None else json.dumps(v, default=str) for v in data[c].to_list()],
            pl.String,
        )
        for c, t in data.schema.items()
        if t.is_nested()
    )


def write(data: pl.DataFrame, path: Path, force: bool) -> None:
    if path.exists() and not force:
        raise SystemExit(f"{path} already exists. Add --force to replace it.")
    kind = path.suffix.lower()
    if kind in (".csv", ".tsv", ".xlsx"):
        data = nested_to_text(data)
    if kind == ".parquet":
        data.write_parquet(path)
    elif kind == ".json":
        data.write_json(path)
    elif kind in (".ndjson", ".jsonl"):
        data.write_ndjson(path)
    elif kind == ".xlsx":
        long = [
            c
            for c, t in data.schema.items()
            if t.is_integer() and not data[c].is_between(-EXCEL_MAX, EXCEL_MAX).all()
        ]
        data.with_columns(pl.col(long).cast(pl.String)).write_excel(path)
    elif kind in (".csv", ".tsv"):
        data.write_csv(path, separator="\t" if kind == ".tsv" else ",")
    else:
        raise SystemExit(f"Can't write {path.name}: use {KINDS}")
    print(f"Saved {data.height:,} rows to {path}")
