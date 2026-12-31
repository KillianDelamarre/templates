# /// script
# requires-python = ">=3.12"
# dependencies = ["pdfplumber>=0.11"]
# ///
"""Gets the text and tables out of a PDF.

uv run recipes/pdf_to_text.py report.pdf

Makes report.txt, and one CSV file per table, next to it. Tables in PDFs are only lines and words on a page, so check
the result. Scanned pages are pictures without text: run them through https://ocrmypdf.readthedocs.io first.
"""

import csv
import sys
from pathlib import Path

import pdfplumber


def extract(path: Path) -> tuple[list[str], list[list[list[str]]]]:
    """The text of each page, and every table as rows of cells."""
    pages, tables = [], []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
            for table in page.extract_tables():
                tables.append([[cell or "" for cell in row] for row in table])
    return pages, tables


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: uv run recipes/pdf_to_text.py FILE.pdf")
    path = Path(sys.argv[1])
    if not path.is_file():
        raise SystemExit(f"There is no file {path}")
    pages, tables = extract(path)
    outputs = [path.with_suffix(".txt")]
    outputs += [path.with_name(f"{path.stem}-table-{n}.csv") for n in range(1, len(tables) + 1)]
    if existing := [str(output) for output in outputs if output.exists()]:
        raise SystemExit(f"These files already exist: {', '.join(existing)}")

    outputs[0].write_text("\n\n".join(pages) + "\n", encoding="utf-8")
    for output, table in zip(outputs[1:], tables, strict=True):
        with output.open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(table)
    empty = [str(n) for n, text in enumerate(pages, 1) if not text.strip()]
    if empty:
        print(f"No text on page {', '.join(empty)}. Is it scanned?")
    print(f"Wrote {len(outputs)} files, starting with {outputs[0]}")


if __name__ == "__main__":
    main()
