#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "httpx2>=2.18",
#   "polars>=2.2",
#   "xlsxwriter>=3.2",
# ]
# ///
"""Download every page of a JSON API into one file.

uv run scripts/fetch_api.py https://api.example.com/orders orders.csv
uv run scripts/fetch_api.py https://api.example.com/orders orders.json --items data --next paging.next
uv run scripts/fetch_api.py https://api.example.com/orders orders.csv --header 'Authorization: Bearer $TOKEN'

Follows `Link: rel="next"` headers automatically. Otherwise it uses --next, the field that holds
the next page's address, or --page, the parameter that holds the page number.
Keep $NAME in single quotes: it's read from the environment, so secrets stay out of your history.
"""

import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx2 as httpx
import polars as pl

from files import write

BUSY = {429, 500, 502, 503, 504}


def get(
    client: httpx.Client, url: str, params: dict[str, Any], attempts: int = 5
) -> httpx.Response:
    for attempt in range(1, attempts + 1):
        wait = 2 ** (attempt - 1)
        try:
            # Added to the address, so filters already in it are kept.
            response = client.get(httpx.URL(url).copy_merge_params(params))
            if response.status_code not in BUSY or attempt == attempts:
                return response.raise_for_status()
            if (after := response.headers.get("retry-after", "")).isdigit():
                wait = min(int(after), 60)
        except httpx.TransportError:
            if attempt == attempts:
                raise
        time.sleep(wait)
    raise AssertionError("unreachable")


def dig(body: Any, path: str | None) -> Any:
    """Finds a nested value: dig(body, "paging.next")."""
    for part in path.split(".") if path else []:
        body = body.get(part) if isinstance(body, dict) else None
    return body


def fetch(client: httpx.Client, args: argparse.Namespace) -> list[Any]:
    rows: list[Any] = []
    previous = None
    url, page = args.url, args.first_page
    for number in range(1, args.max_pages + 1):
        response = get(client, url, {args.page: page} if args.page else {})
        body = response.json()
        items = dig(body, args.items)
        if not isinstance(items, list):
            raise SystemExit(
                "The response isn't a list. Use --items to name the field that holds the rows."
            )
        if args.page and items == previous:
            return rows  # Some APIs repeat the last page instead of giving an empty one.
        previous = items
        rows += items
        print(f"Page {number}: {len(rows):,} rows so far")

        following = response.links.get("next", {}).get("url")
        if not following and args.next:
            following = dig(body, args.next)
        if following:
            following = urljoin(str(response.url), following)
            # Never send your credentials to a different site.
            if urlsplit(following)[:2] != urlsplit(args.url)[:2]:
                raise SystemExit(f"Stopped: the next page is on a different site ({following})")
            url = following
            args.page = None
        elif args.page and items:
            page += 1
        else:
            return rows
    print(f"Stopped at --max-pages {args.max_pages}. There may be more.")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Download every page of a JSON API")
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--items", help="Field that holds the rows, such as data or result.items")
    parser.add_argument("--next", help="Field that holds the next page's address")
    parser.add_argument("--page", help="Page number parameter, such as page")
    parser.add_argument("--first-page", type=int, default=1)
    parser.add_argument(
        "--header", action="append", default=[], help="'Name: value'. Can be repeated."
    )
    parser.add_argument("--max-pages", type=int, default=1000)
    parser.add_argument("--force", action="store_true", help="Replace the output if it exists")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        raise SystemExit(f"{args.output} already exists. Add --force to replace it.")

    headers = {}
    for header in args.header:
        for name in re.findall(r"\$\{?([A-Za-z_]\w*)", header):
            if name not in os.environ:
                raise SystemExit(f"${name} isn't set. Set it with: export {name}=...")
        name, _, value = os.path.expandvars(header).partition(":")
        headers[name.strip()] = value.strip()
    try:
        with httpx.Client(headers=headers, timeout=30) as client:
            rows = fetch(client, args)
    except httpx.HTTPError as error:
        raise SystemExit(f"Request failed: {error}") from error
    if args.output.suffix == ".json":
        args.output.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
        print(f"Saved {len(rows):,} rows to {args.output}")
    else:
        write(pl.DataFrame(rows, infer_schema_length=None), args.output, args.force)


if __name__ == "__main__":
    main()
