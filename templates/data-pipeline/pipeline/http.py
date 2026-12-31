"""Reads paginated JSON APIs, retrying when the server is busy or the connection drops."""

import time
from collections.abc import Iterator
from typing import Any

import httpx2 as httpx

RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_WAIT_SECONDS = 60


def get_with_retry(
    client: httpx.Client,
    url: str,
    params: dict[str, Any],
    attempts: int = 5,
    follow_redirects: bool = False,
) -> httpx.Response:
    follow = follow_redirects or client.follow_redirects
    for attempt in range(1, attempts + 1):
        wait = min(2 ** (attempt - 1), MAX_WAIT_SECONDS)
        try:
            # Added to the address, so filters already in it are kept.
            response = client.get(httpx.URL(url).copy_merge_params(params), follow_redirects=follow)
        except httpx.TransportError:
            if attempt == attempts:
                raise
        else:
            if response.status_code not in RETRY_STATUSES or attempt == attempts:
                return response.raise_for_status()
            retry_after = response.headers.get("retry-after", "")
            if retry_after.isdigit():
                wait = min(int(retry_after), MAX_WAIT_SECONDS)
        time.sleep(wait)
    raise AssertionError("unreachable")


def fetch_pages(
    client: httpx.Client, url: str, params: dict[str, Any] | None = None, page_size: int = 100
) -> Iterator[dict[str, Any]]:
    """Yields rows from an API that takes `page` and `limit` and returns a JSON list.

    APIs paginate differently, so adjust this to match yours.
    """
    page, previous = 1, None
    while True:
        query = {**(params or {}), "page": page, "limit": page_size}
        rows = get_with_retry(client, url, query).json()
        # A short page isn't always the last: many APIs give fewer rows than asked for. Some repeat
        # the last page instead of giving an empty one.
        if not rows or rows == previous:
            return
        yield from rows
        page, previous = page + 1, rows
