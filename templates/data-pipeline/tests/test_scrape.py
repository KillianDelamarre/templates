from datetime import UTC, datetime

import httpx2 as httpx
import polars as pl
import pytest

from pipeline import scrape
from pipeline.scrape import Page, text

PAGES = {
    "/robots.txt": "User-agent: *\nDisallow: /private\nCrawl-delay: 3",
    "/books": """<article><h3> Emma </h3><b>£9.50</b></article>
        <article><h3>Ulysses</h3><b>£12.00</b></article>
        <a class="next" href="books?page=2">Next</a>""",
    "/books?page=2": "<article><h3>Dracula</h3><b>£7.25</b></article>",
    "/private": "<article><h3>Secret</h3><b>£1</b></article>",
    "/changed": "<article><h2>Emma</h2></article>",
    "/empty": "<p>New design!</p>",
    "/loop": '<article><h3>A</h3><b>£1</b></article><a class="next" href="/loop">Next</a>',
    "/away": '<article><h3>A</h3><b>£1</b></article><a class="next" href="//b.test/">Next</a>',
}


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    recorded: list[float] = []
    monkeypatch.setattr(scrape.time, "sleep", recorded.append)
    return recorded


def books(page: Page) -> list[dict]:
    """Example parser: one row per book."""
    return [
        {"title": text(book, "h3"), "price": float(text(book, "b").removeprefix("£"))}
        for book in page.css("article")
    ]


def read(path: str, robots: int = 200) -> list[dict]:
    def server(request: httpx.Request) -> httpx.Response:
        assert request.headers["user-agent"] == scrape.USER_AGENT
        target = request.url.raw_path.decode()
        return httpx.Response(robots if target == "/robots.txt" else 200, text=PAGES[target])

    with httpx.Client(transport=httpx.MockTransport(server)) as client:
        return list(scrape.scrape(client, f"https://a.test{path}", books, next_link="a.next"))


def test_reads_every_page_politely(waits: list[float]) -> None:
    rows = read("/books")
    assert [row["title"] for row in rows] == ["Emma", "Ulysses", "Dracula"]
    assert sum(row["price"] for row in rows) == 28.75
    assert waits == [3]


def test_respects_robots_txt() -> None:
    with pytest.raises(PermissionError, match="robots"):
        read("/private")
    assert len(read("/private", robots=404)) == 1


def test_follows_a_moved_robots_txt() -> None:
    def server(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt" and request.url.host == "a.test":
            return httpx.Response(301, headers={"location": "https://www.a.test/robots.txt"})
        return httpx.Response(200, text=PAGES[request.url.path])

    client = httpx.Client(transport=httpx.MockTransport(server))
    with client, pytest.raises(PermissionError, match="robots"):
        list(scrape.scrape(client, "https://a.test/private", books))


@pytest.mark.parametrize(
    ("path", "message"),
    [("/changed", "'h3'"), ("/empty", "no rows"), ("/away", "different site")],
)
def test_a_changed_site_is_noticed(path: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        read(path)


def test_a_loop_ends() -> None:
    assert len(read("/loop")) == 1


def test_rows_fit_a_source() -> None:
    """Pages rarely say when a row changed, so the time of the visit is the cursor."""
    rows = pl.DataFrame(read("/books")).with_columns(scraped_at=pl.lit(datetime.now(UTC)))
    assert rows["title"].is_unique().all()
