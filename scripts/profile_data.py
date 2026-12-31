#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "polars>=2.2",
#   "fastexcel>=0.12",
# ]
# ///
"""Describe a data file: types, missing values, duplicates and unusual values per column.

uv run scripts/profile_data.py orders.csv
"""

import argparse
from pathlib import Path

import polars as pl

from files import read


def notes(column: pl.Series) -> str:
    """Things worth checking. They aren't always mistakes."""
    values, found = column.drop_nulls(), []
    if values.is_empty():
        return "empty"
    if values.n_unique() == 1:
        found.append("only one value")
    elif values.n_unique() == column.len():
        found.append("unique")
    if column.dtype.is_numeric():
        low, high = values.quantile(0.25), values.quantile(0.75)
        spread = 3 * (high - low)
        outliers = values.filter((values < low - spread) | (values > high + spread)).len()
        if spread and outliers:
            found.append(f"{outliers:,} far from the rest")
    elif column.dtype == pl.String:
        trimmed = values.str.strip_chars()
        if blank := (trimmed == "").sum():
            found.append(f"{blank:,} blank")
        if padded := ((trimmed != values) & (trimmed != "")).sum():
            found.append(f"{padded:,} with extra spaces")
        if trimmed.str.to_lowercase().n_unique() < trimmed.n_unique():
            found.append("same text in different cases")
    return ", ".join(found)


def describe(column: pl.Series) -> dict[str, str]:
    values = column.drop_nulls()
    nested = column.dtype.is_nested()
    common = (
        "" if nested or values.is_empty() else str(values.value_counts(sort=True)[column.name][0])
    )
    return {
        "column": column.name,
        "type": str(column.dtype),
        "missing": f"{column.null_count() / max(column.len(), 1):.1%}",
        "distinct": "" if nested else f"{values.n_unique():,}",
        "min": "" if nested or values.is_empty() else str(values.min())[:20],
        "max": "" if nested or values.is_empty() else str(values.max())[:20],
        "most common": common[:20],
        "notes": "" if nested else notes(column),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Describe a data file")
    parser.add_argument("input", type=Path)
    parser.add_argument("--sheet", help="Excel sheet to read. Defaults to the first.")
    args = parser.parse_args()
    data = read(args.input, args.sheet)

    duplicates = data.height - data.unique().height
    print(f"{data.height:,} rows, {data.width} columns, {duplicates:,} duplicate rows")
    with pl.Config(
        tbl_rows=-1,
        tbl_cols=-1,
        tbl_width_chars=200,
        fmt_str_lengths=80,
        tbl_hide_dataframe_shape=True,
        tbl_hide_column_data_types=True,
    ):
        print(pl.DataFrame([describe(column) for column in data.iter_columns()]))


if __name__ == "__main__":
    main()
