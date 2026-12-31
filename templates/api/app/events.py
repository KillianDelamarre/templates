"""Live updates: tells a user's open pages that something changed, whichever server they're on."""

import asyncio
import json
import logging
from collections import defaultdict
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager

import psycopg
from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import func, make_url, select
from sqlalchemy.orm import Session

from app.auth import CurrentUser
from app.config import get_settings
from app.db import Db

router = APIRouter(tags=["events"])
log = logging.getLogger("uvicorn.error")

# Streams end after this long and clients reconnect, which checks again that they're signed in.
STREAM_SECONDS = 600

Queue = asyncio.Queue[ServerSentEvent | None]


def publish(db: Session, user_id: int, event: str, **data: object) -> None:
    """Sent when the caller commits. Keep data small, such as an id: Postgres allows 8000 bytes."""
    message = json.dumps({"user_id": user_id, "event": event, "data": data})
    db.execute(select(func.pg_notify("events", message)))


class Hub:
    """Passes events from Postgres to the streams open on this server, over one connection."""

    def __init__(self) -> None:
        self.queues: dict[int, set[Queue]] = defaultdict(set)

    @contextmanager
    def subscribe(self, user_id: int) -> Iterator[Queue]:
        queue: Queue = asyncio.Queue(maxsize=100)
        self.queues[user_id].add(queue)
        try:
            yield queue
        finally:
            self.queues[user_id].discard(queue)
            if not self.queues[user_id]:
                del self.queues[user_id]

    def end(self, queue: Queue) -> None:
        """Ends a stream that has missed events. The client reconnects and loads fresh data."""
        while not queue.empty():
            queue.get_nowait()
        queue.put_nowait(None)

    def send(self, message: str) -> None:
        body = json.loads(message)
        for queue in self.queues.get(body["user_id"], ()):
            if queue.full():
                self.end(queue)
            else:
                queue.put_nowait(ServerSentEvent(event=body["event"], data=body["data"]))

    async def listen(self) -> None:
        url = make_url(get_settings().database_url).set(drivername="postgresql")
        address = url.render_as_string(hide_password=False)
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(
                    address, autocommit=True, keepalives_idle=30, keepalives_interval=10
                ) as connection:
                    await connection.execute("listen events")
                    for queue in [queue for queues in self.queues.values() for queue in queues]:
                        self.end(queue)
                    async for notice in connection.notifies():
                        self.send(notice.payload)
            except psycopg.OperationalError as error:
                log.warning("Live updates are paused, trying again: %s", error)
            await asyncio.sleep(2)


hub = Hub()


@router.get("/events", response_class=EventSourceResponse)
async def stream(db: Db, user: CurrentUser) -> AsyncIterator[ServerSentEvent]:
    """Stays open and sends the user's events. Load your data again after each "ready"."""
    user_id = user.id
    # Otherwise every open page would keep a database connection to itself.
    await run_in_threadpool(db.close)
    clock = asyncio.get_running_loop().time
    end = clock() + STREAM_SECONDS
    with hub.subscribe(user_id) as queue:
        yield ServerSentEvent(event="ready", data={})
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), end - clock())
            except TimeoutError:
                return
            if event is None:
                return
            yield event
