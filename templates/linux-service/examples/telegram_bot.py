"""A Telegram bot that answers only you. An alternative to service/work.py:

1. In Telegram, send /newbot to @BotFather, which gives you a token.
2. Run: cp examples/telegram_bot.py service/work.py && uv add httpx2 && rm tests/test_work.py
3. In .env, or /etc/<name>.env once installed, set BOT_TOKEN and INTERVAL_SECONDS=2.
4. Run it and send your bot a message. It prints your chat id: set that as BOT_CHAT_ID.
"""

import logging
import shutil

import httpx2 as httpx
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from service.config import Settings

log = logging.getLogger(__name__)
# It logs every address it opens, and Telegram's contain the token.
logging.getLogger("httpx2").setLevel(logging.WARNING)

# How long Telegram may wait for a message before answering. Must be shorter than TimeoutStopSec in
# deploy/always.service, because the service can't stop while it waits.
WAIT_SECONDS = 20


class BotSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    bot_token: SecretStr
    bot_chat_id: int | None = None


def reply(message: str, settings: Settings) -> str:
    """What the bot answers. Add your own commands here."""
    if message == "/disk":
        disk = shutil.disk_usage(settings.disk_path)
        return f"{settings.disk_path} is {100 * disk.used / disk.total:.0f}% full"
    return "I know one command: /disk"


def call(client: httpx.Client, method: str, **data: object) -> list[dict]:
    try:
        answer = client.post(method, json=data).json()
    except httpx.TransportError as error:
        raise ConnectionError(f"Can't reach Telegram ({type(error).__name__})") from None
    if not answer["ok"]:
        raise RuntimeError(f"Telegram refused {method}: {answer['description']}")
    return answer["result"]


def work(settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
    """Waits for messages and answers them."""
    bot = BotSettings()  # pyright: ignore[reportCallIssue]
    address = f"https://api.telegram.org/bot{bot.bot_token.get_secret_value()}/"
    with httpx.Client(base_url=address, timeout=WAIT_SECONDS + 10, transport=transport) as client:
        updates = call(client, "getUpdates", timeout=WAIT_SECONDS)
        if updates:
            # Asking for what comes next tells Telegram that these are done. This comes first, so
            # nothing is answered twice, even after a restart.
            call(client, "getUpdates", offset=updates[-1]["update_id"] + 1, timeout=0, limit=1)
        for update in updates:
            message = update.get("message", {})
            if "text" not in message:
                continue
            chat = message["chat"]["id"]
            if chat != bot.bot_chat_id:
                # Anyone can find a bot and write to it.
                log.warning("Ignored a message from chat %s. Is it you? Set BOT_CHAT_ID", chat)
                continue
            try:
                call(client, "sendMessage", chat_id=chat, text=reply(message["text"], settings))
            except Exception:
                log.exception("Couldn't answer a message")
