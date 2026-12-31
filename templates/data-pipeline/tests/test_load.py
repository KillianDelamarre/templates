from collections.abc import Iterator
from datetime import datetime

import duckdb
import polars as pl
import pytest

from pipeline.load import last_cursor, load_source, upsert
from pipeline.sources import Source

DAY_1, DAY_2, DAY_3 = (datetime(2026, 1, day) for day in (1, 2, 3))


def rows(*values: tuple[int | None, str, datetime]) -> pl.DataFrame:
    schema = {"id": pl.Int64, "name": pl.String, "updated_at": pl.Datetime}
    return pl.DataFrame(values, schema=schema, orient="row")


SOURCE = Source("things", key="id", cursor="updated_at", fetch=lambda since: rows())


@pytest.fixture
def db() -> Iterator[duckdb.DuckDBPyConnection]:
    with duckdb.connect() as connection:
        yield connection


def contents(db: duckdb.DuckDBPyConnection) -> list[tuple]:
    return db.execute("select id, name from raw.things order by id").fetchall()


def test_changed_rows_replace_old_ones(db: duckdb.DuckDBPyConnection) -> None:
    upsert(db, SOURCE, rows((1, "a", DAY_1), (2, "b", DAY_1)))
    upsert(db, SOURCE, rows((2, "b2", DAY_2), (3, "c", DAY_2)))
    assert contents(db) == [(1, "a"), (2, "b2"), (3, "c")]


def test_newest_version_in_a_batch_wins(db: duckdb.DuckDBPyConnection) -> None:
    upsert(db, SOURCE, rows((1, "new", DAY_2), (1, "old", DAY_1)))
    assert contents(db) == [(1, "new")]


def test_new_columns_are_added(db: duckdb.DuckDBPyConnection) -> None:
    upsert(db, SOURCE, rows((1, "a", DAY_1)))
    upsert(db, SOURCE, rows((2, "b", DAY_2)).with_columns(size=pl.lit(5)))
    assert db.execute("select id, size from raw.things order by id").fetchall() == [
        (1, None),
        (2, 5),
    ]


def test_types_widen_instead_of_losing_detail(db: duckdb.DuckDBPyConnection) -> None:
    def batch(key: int, amount: object, note: object) -> pl.DataFrame:
        return rows((key, "a", DAY_1)).with_columns(amount=pl.lit(amount), note=pl.lit(note))

    # Whole numbers then decimals, and a column that starts out empty.
    upsert(db, SOURCE, batch(1, 10, None))
    upsert(db, SOURCE, batch(2, 10.75, "hello"))
    upsert(db, SOURCE, batch(3, 3, None))
    assert db.execute("select amount, note from raw.things order by id").fetchall() == [
        (10, None),
        (10.75, "hello"),
        (3, None),
    ]


def test_a_failed_batch_changes_nothing(db: duckdb.DuckDBPyConnection) -> None:
    upsert(db, SOURCE, rows((1, "a", DAY_1)))
    bad = pl.DataFrame({"id": [1], "name": ["x"], "updated_at": ["not a date"]})
    with pytest.raises(duckdb.Error):
        upsert(db, SOURCE, bad)
    assert contents(db) == [(1, "a")]


def test_missing_keys_are_rejected(db: duckdb.DuckDBPyConnection) -> None:
    with pytest.raises(ValueError, match="no id"):
        upsert(db, SOURCE, rows((None, "a", DAY_1)))


def test_each_run_continues_from_the_last(db: duckdb.DuckDBPyConnection) -> None:
    asked: list[datetime | None] = []

    def fetch(since: datetime | None) -> pl.DataFrame:
        asked.append(since)
        return rows((1, "a", DAY_1), (2, "b", DAY_3)) if since is None else rows()

    source = Source("things", key="id", cursor="updated_at", fetch=fetch)
    assert load_source(db, source) == 2
    assert load_source(db, source) == 0
    assert asked == [None, DAY_3]
    assert last_cursor(db, source) == DAY_3
