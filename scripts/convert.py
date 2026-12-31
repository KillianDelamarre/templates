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
from pathlib import Path

from files import read, write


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
