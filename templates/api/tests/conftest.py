"""Tests run against a real Postgres database whose name ends in _test."""

import os
from collections.abc import Callable, Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from scripts.setup import create_database

url = make_url(get_settings().database_url)
if not str(url.database).endswith("_test"):
    url = url.set(database=f"{url.database}_test")
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
get_settings.cache_clear()

from app.auth import create_key  # noqa: E402
from app.db import get_db, get_engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    create_database(os.environ["DATABASE_URL"])
    command.upgrade(Config(toml_file="pyproject.toml"), "head")


@pytest.fixture
def db() -> Iterator[Session]:
    """Each test runs in a transaction that is rolled back at the end."""
    with get_engine().connect() as connection, connection.begin() as transaction:
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def make_client(db: Session) -> Iterator[Callable[[], TestClient]]:
    """Creates clients that each have their own API key."""
    app.dependency_overrides[get_db] = lambda: db

    def make() -> TestClient:
        _, key = create_key(db, "test")
        return TestClient(app, headers={"X-API-Key": key})

    yield make
    app.dependency_overrides.clear()


@pytest.fixture
def client(make_client: Callable[[], TestClient]) -> TestClient:
    return make_client()
