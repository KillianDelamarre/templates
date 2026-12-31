import httpx2 as httpx
import pytest

from pipeline import http


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    recorded: list[int] = []
    monkeypatch.setattr(http.time, "sleep", recorded.append)
    return recorded


@pytest.mark.parametrize("most", [100, 1])
@pytest.mark.parametrize("repeats_last_page", [False, True])
def test_reads_every_page(most: int, repeats_last_page: bool) -> None:
    """`most` is how many rows the server gives per page, whatever was asked for."""
    data = [{"id": n} for n in range(5)]

    def server(request: httpx.Request) -> httpx.Response:
        assert request.url.params["status"] == "paid"
        page, limit = (int(request.url.params[name]) for name in ("page", "limit"))
        limit = min(limit, most)
        if repeats_last_page:
            page = min(page, -(-len(data) // limit))
        return httpx.Response(200, json=data[(page - 1) * limit : page * limit])

    with httpx.Client(transport=httpx.MockTransport(server)) as client:
        url = "https://api.test/x?status=paid"
        assert list(http.fetch_pages(client, url, page_size=2)) == data


def test_retries_when_busy_and_respects_retry_after(waits: list[int]) -> None:
    responses = iter(
        [httpx.Response(429, headers={"retry-after": "7"}), httpx.Response(503)]
        + [httpx.Response(200, json=[])]
    )
    with httpx.Client(transport=httpx.MockTransport(lambda _: next(responses))) as client:
        assert http.get_with_retry(client, "https://api.test/x", {}).status_code == 200
    assert waits == [7, 2]


def test_client_errors_fail_at_once(waits: list[int]) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(401))
    with httpx.Client(transport=transport) as client, pytest.raises(httpx.HTTPStatusError):
        http.get_with_retry(client, "https://api.test/x", {})
    assert waits == []
