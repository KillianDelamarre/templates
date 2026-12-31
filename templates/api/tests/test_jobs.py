"""Background jobs, and the live updates they send."""

import socket
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx2 as httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app import jobs
from app.db import get_engine
from app.main import app
from app.models import Item, Job
from tests.conftest import sign_in


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """What the `note` job was called with."""
    made: list[int] = []

    def note(db: Session, number: int) -> None:
        made.append(number)
        if number < 0:
            raise RuntimeError("negative")

    monkeypatch.setitem(jobs.JOBS, "note", note)
    return made


def add(db: Session, number: int, **values: object) -> None:
    db.add(Job(name="note", data={"number": number}, run_at=datetime.now(UTC), **values))
    db.commit()


def test_an_import_happens_in_the_background(client: TestClient, db: Session) -> None:
    assert client.post("/items/import", json={"names": ["a", "b"]}).status_code == 202
    assert client.get("/items").json() == []
    assert jobs.run_next(db)
    assert [item["name"] for item in client.get("/items").json()] == ["a", "b"]
    assert not jobs.run_next(db)


def test_a_job_waits_for_its_time(db: Session, calls: list[int]) -> None:
    add(db, 1)
    db.execute(update(Job).values(run_at=datetime.now(UTC) + timedelta(hours=1)))
    assert not jobs.run_next(db)
    db.execute(update(Job).values(run_at=datetime.now(UTC)))
    assert jobs.run_next(db)
    assert calls == [1]


def test_a_failing_job_is_retried_then_kept(db: Session, calls: list[int]) -> None:
    add(db, -1)
    for _ in range(jobs.MAX_ATTEMPTS):
        assert jobs.run_next(db)
        assert not jobs.run_next(db)  # It waits before trying again.
        db.execute(update(Job).values(run_at=datetime.now(UTC)))
    assert not jobs.run_next(db)
    kept = db.scalars(select(Job).execution_options(populate_existing=True)).one()
    assert kept.failed_at and kept.error == "RuntimeError('negative')"
    assert len(calls) == jobs.MAX_ATTEMPTS


def test_a_job_that_kills_the_worker_is_given_up(db: Session, calls: list[int]) -> None:
    add(db, 1, attempts=jobs.MAX_ATTEMPTS)
    assert jobs.run_next(db)
    assert not jobs.run_next(db)
    assert calls == []


def test_a_job_taken_over_by_another_worker_saves_nothing(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/items/import", json={"names": ["a"]})
    original = jobs.JOBS["import_items"]

    def slow(session: Session, **data: object) -> None:
        original(session, **data)
        session.execute(update(Job).values(attempts=Job.attempts + 1))

    monkeypatch.setitem(jobs.JOBS, "import_items", slow)
    jobs.run_next(db)
    assert db.scalars(select(Item)).all() == []


def test_two_workers_never_take_the_same_job(ids: dict[str, int], calls: list[int]) -> None:
    def work() -> None:
        with Session(get_engine()) as db:
            while jobs.run_next(db):
                pass

    with Session(get_engine()) as db:
        db.execute(delete(Job))
        for number in range(40):
            add(db, number)
    threads = [threading.Thread(target=work) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert sorted(calls) == list(range(40))


@pytest.fixture
def server(ids: dict[str, int]) -> Iterator[str]:
    """The app on a real port, because streams need one."""
    with socket.socket() as chosen:
        chosen.bind(("127.0.0.1", 0))
        port = chosen.getsockname()[1]
    config = uvicorn.Config(app, port=port, log_level="warning", timeout_graceful_shutdown=1)
    running = uvicorn.Server(config)
    thread = threading.Thread(target=running.run)
    thread.start()
    while not running.started:
        time.sleep(0.02)
    time.sleep(0.3)  # Until it's listening to Postgres.
    yield f"http://127.0.0.1:{port}"
    running.should_exit = True
    thread.join(timeout=10)


def test_people_get_only_their_own_live_updates(server: str, ids: dict[str, int]) -> None:
    ann, bob = (
        httpx.Client(
            base_url=server,
            headers={"Authorization": f"Bearer {sign_in(name).json()['token']}"},
            timeout=10,
        )
        for name in ("ann", "bob")
    )
    with ann, bob, ann.stream("GET", "/events") as stream:
        lines = (line for line in stream.iter_lines() if line)
        assert next(lines) == "event: ready"
        next(lines)
        for person, names in ((bob, ["x"]), (ann, ["a", "b"])):
            assert person.post("/items/import", json={"names": names}).status_code == 202
            with Session(get_engine()) as db:
                assert jobs.run_next(db)
        assert next(lines) == "event: items-imported"
        assert next(lines) == 'data: {"count": 2}'
    assert httpx.get(f"{server}/events").status_code == 401
