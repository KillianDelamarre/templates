import json
import logging

import httpx2 as httpx
import pytest

from examples import telegram_bot
from service.config import Settings

TOKEN = "123:very-secret"  # noqa: S105


class Telegram:
    """Stands in for Telegram's servers."""

    def __init__(self, *messages: tuple[int, str]) -> None:
        self.updates = [
            {"update_id": number, "message": {"chat": {"id": chat}, "text": text}}
            for number, (chat, text) in enumerate(messages, start=10)
        ]
        self.sent: list[tuple[int, str]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body, method = json.loads(request.content), request.url.path.removeprefix(f"/bot{TOKEN}/")
        if method == "sendMessage":
            self.sent.append((body["chat_id"], body["text"]))
            return httpx.Response(200, json={"ok": True, "result": {}})
        assert method == "getUpdates"
        # Like Telegram, forgets what comes before the offset.
        first = body.get("offset", 0)
        self.updates = [update for update in self.updates if update["update_id"] >= first]
        return httpx.Response(200, json={"ok": True, "result": self.updates})


@pytest.fixture(autouse=True)
def bot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", TOKEN)
    monkeypatch.setenv("BOT_CHAT_ID", "7")


def run(server: object) -> None:
    telegram_bot.work(Settings(), httpx.MockTransport(server))  # pyright: ignore[reportArgumentType]


def test_answers_its_owner_once() -> None:
    telegram = Telegram((7, "/disk"), (7, "hello"))
    run(telegram)
    run(telegram)
    assert [chat for chat, _ in telegram.sent] == [7, 7]
    assert "% full" in telegram.sent[0][1]
    assert "/disk" in telegram.sent[1][1]


def test_ignores_strangers(caplog: pytest.LogCaptureFixture) -> None:
    telegram = Telegram((8, "/disk"))
    run(telegram)
    assert telegram.sent == []
    assert "chat 8" in caplog.text


def test_the_token_never_reaches_the_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"no route to {request.url}")

    def refused(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"ok": False, "description": "Unauthorized"})

    run(Telegram((7, "/disk")))
    for server, message in ((broken, "Can't reach Telegram"), (refused, "Unauthorized")):
        try:
            run(server)
        except Exception as error:
            assert message in str(error)
            logging.getLogger().exception("This run failed")
    assert caplog.text.count("This run failed") == 2
    assert TOKEN not in caplog.text
