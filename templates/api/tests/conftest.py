"""Tests run against a real Postgres database whose name ends in _test."""

import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import count

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import delete, make_url, select
from sqlalchemy.orm import Session

from app.config import get_settings
from scripts.setup import create_database

url = make_url(get_settings().database_url)
if not str(url.database).endswith("_test"):
    url = url.set(database=f"{url.database}_test")
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
get_settings.cache_clear()

from app.db import get_db, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import RateLimit, User  # noqa: E402

PASSWORD = "correct-horse-battery"


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    create_database(os.environ["DATABASE_URL"])
    command.upgrade(Config(toml_file="pyproject.toml"), "head")


@pytest.fixture
def db() -> Iterator[Session]:
    """Each test runs in a transaction that is rolled back at the end."""
    with get_engine().connect() as connection, connection.begin() as transaction:
        with Session(
            connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as session:
            yield session
        transaction.rollback()


@dataclass
class Person:
    client: TestClient
    email: str


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """Emails that would have been sent: (to, subject, text)."""
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr("app.email.send_email", lambda *email: sent.append(email))
    return sent


@pytest.fixture
def visitor(db: Session, outbox: list) -> Iterator[TestClient]:
    """Someone who isn't signed in."""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_person(visitor: TestClient) -> Callable[[], Person]:
    """Creates people who have signed up and signed in."""
    numbers = count(1)

    def make() -> Person:
        body = {"email": f"person{next(numbers)}@example.com", "password": PASSWORD}
        assert visitor.post("/auth/sign-up", json=body).status_code == 201
        token = visitor.post("/auth/sign-in", json=body).json()["token"]
        return Person(TestClient(app, headers={"Authorization": f"Bearer {token}"}), body["email"])

    return make


@pytest.fixture
def client(make_person: Callable[[], Person]) -> TestClient:
    return make_person().client


@pytest.fixture
def ids(outbox: list) -> Iterator[dict[str, int]]:
    """Two users saved for real, by name, for tests that need several connections."""
    emails = {name: f"{name}@saved.example.com" for name in ("ann", "bob")}
    for email in emails.values():
        body = {"email": email, "password": PASSWORD}
        assert TestClient(app).post("/auth/sign-up", json=body).status_code == 201
    with Session(get_engine()) as db:
        yield {
            n: db.scalars(select(User.id).where(User.email == e)).one() for n, e in emails.items()
        }
        db.rollback()
        db.execute(delete(User).where(User.email.in_(emails.values())))
        db.execute(delete(RateLimit))
        db.commit()


def sign_in(name: str) -> Response:
    body = {"email": f"{name}@saved.example.com", "password": PASSWORD}
    return TestClient(app).post("/auth/sign-in", json=body)
