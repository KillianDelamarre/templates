"""Database connection. Routes get a session through the `Db` dependency."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def get_db() -> Iterator[Session]:
    # Objects stay usable after a commit without a new query, so the connection is freed at once
    # rather than held while an email is sent.
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]
