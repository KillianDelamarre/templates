"""Reads websites that have no API or download. Check for one first: pages change without warning.

Only take what the site's terms allow, and be careful with personal data.
"""

import time
from collections.abc import Callable, Iterator
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser as Page
from selectolax.lexbor import LexborNode as Node

from pipeline.http import get_with_retry

# Says who is asking. Adding a web page or email that explains your project is polite.
USER_AGENT = "data-pipeline"
SECONDS_BETWEEN_PAGES = 1.0


def site_rules(client: httpx.Client, url: str) -> RobotFileParser:
    """Reads the site's robots.txt, which says what programs may visit."""
    rules = RobotFileParser()
    try:
        address = urljoin(url, "/robots.txt")
        text = get_with_retry(client, address, {}, follow_redirects=True).text
    except httpx.HTTPStatusError as error:
        if error.response.status_code >= 500:
            raise
        text = ""  # No robots.txt means no rules.
    rules.parse(text.splitlines())
    return rules


def text(node: Page | Node, selector: str) -> str:
    """The text of the first match. Fails if there is none, which means the page has changed."""
    found = node.css_first(selector)
    if found is None:
        raise ValueError(f"Nothing matches {selector!r}. Has the page changed?")
    return found.text(strip=True)


def scrape(
    client: httpx.Client,
    url: str,
    parse: Callable[[Page], list[dict[str, Any]]],
    next_link: str | None = None,
    max_pages: int = 1000,
) -> Iterator[dict[str, Any]]:
    """Yields the rows `parse` finds on each page. `next_link` selects the link to the next page."""
    client.headers["user-agent"] = USER_AGENT
    rules = site_rules(client, url)
    pause = max(SECONDS_BETWEEN_PAGES, float(rules.crawl_delay(USER_AGENT) or 0))
    seen: set[str] = set()
    while url not in seen:
        if len(seen) == max_pages:
            raise ValueError(
                f"Stopped after {max_pages} pages. Raise max_pages if that's expected."
            )
        if not rules.can_fetch(USER_AGENT, url):
            raise PermissionError(f"The site's robots.txt doesn't allow {url}")
        if seen:
            time.sleep(pause)
        seen.add(url)
        page = Page(get_with_retry(client, url, {}).text)
        rows = parse(page)
        if not rows:
            # An empty result usually means a new layout, which would otherwise go unnoticed.
            raise ValueError(f"Found no rows on {url}. Has the page changed?")
        yield from rows

        link = page.css_first(next_link) if next_link else None
        address = link.attributes.get("href") if link else None
        if not address:
            return
        following = urljoin(url, address)
        if urlsplit(following).netloc != urlsplit(url).netloc:
            raise ValueError(f"The next page is on a different site: {following}")
        url = following
