# /// script
# requires-python = ">=3.12"
# dependencies = ["fastapi>=0.170", "uvicorn>=0.40"]
# ///
"""Receives webhooks: messages that a service sends to your server when something happens.

WEBHOOK_SECRET=some-long-secret uv run recipes/webhooks.py

This follows GitHub's rules: in a repository, open Settings > Webhooks, enter your address and the same secret, and
choose application/json. Other services work alike, with other header names. For Stripe, use the saas template.
"""

import hashlib
import hmac
import json
import os
import sqlite3

from fastapi import APIRouter, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

MAX_BYTES = 1024 * 1024
DATABASE = os.environ.get("WEBHOOK_DB", "webhooks.db")
router = APIRouter()


def signature_matches(secret: str, body: bytes, signature: str) -> bool:
    """Only someone with the secret can make the right signature, so this proves who sent it."""
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    # Takes the same time for every wrong answer, so it can't be guessed bit by bit.
    return hmac.compare_digest(expected.encode(), signature.encode())


def handle(event: str, data: dict) -> None:
    """Your own work. Services expect an answer within seconds, so hand slow work to a background job."""
    print(f"Received {event} from {data.get('repository', {}).get('full_name', 'unknown')}")


def handle_once(delivery: str, event: str, data: dict) -> None:
    """Services send a message again when unsure that it arrived. This skips ones already handled."""
    with sqlite3.connect(DATABASE) as db:
        db.execute("create table if not exists handled (id text primary key)")
        if db.execute("insert or ignore into handled values (?)", [delivery]).rowcount:
            handle(event, data)  # If this fails, the line above is undone, so it can be sent again.


@router.post("/webhooks/github", status_code=204)
async def github(
    request: Request,
    x_hub_signature_256: str = Header(""),
    x_github_event: str = Header(""),
    x_github_delivery: str = Header(""),
) -> None:
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BYTES:
            raise HTTPException(413, "Too large")
    # Checked on the exact bytes received, before reading anything in them.
    if not signature_matches(os.environ["WEBHOOK_SECRET"], body, x_hub_signature_256):
        raise HTTPException(401, "Wrong signature")
    await run_in_threadpool(handle_once, x_github_delivery, x_github_event, json.loads(body))


if __name__ == "__main__":
    import uvicorn

    if not os.environ.get("WEBHOOK_SECRET"):
        raise SystemExit("Set WEBHOOK_SECRET first.")
    app = FastAPI()
    app.include_router(router)
    uvicorn.run(app)
