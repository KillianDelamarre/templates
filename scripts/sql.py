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
from pathlib import Path

import duckdb
import polars as pl

from files import read, write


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
            data = result.pl() if result else pl.DataFrame()
        except duckdb.Error as error:
            raise SystemExit(str(error)) from error

    if args.out:
        write(data, args.out, args.force)
    else:
        with pl.Config(tbl_rows=50, tbl_cols=-1, fmt_str_lengths=60):
            print(data)


if __name__ == "__main__":
    main()
