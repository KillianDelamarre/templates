from collections.abc import Iterator
from datetime import UTC, datetime

import duckdb
import polars as pl
import pytest

from pipeline.load import last_cursor, load_source, upsert
from pipeline.sources import Source

DAY_1, DAY_2, DAY_3 = (datetime(2026, 1, day) for day in (1, 2, 3))


def rows(*values: tuple[int | None, str, datetime | None]) -> pl.DataFrame:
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
    with pytest.raises(ValueError, match="things.updated_at was TIMESTAMP"):
        upsert(db, SOURCE, bad)
    assert contents(db) == [(1, "a")]


def test_missing_keys_and_update_times_are_rejected(db: duckdb.DuckDBPyConnection) -> None:
    with pytest.raises(ValueError, match="no id"):
        upsert(db, SOURCE, rows((None, "a", DAY_1)))
    with pytest.raises(ValueError, match="no updated_at"):
        upsert(db, SOURCE, rows((1, "a", None)))


def test_a_late_older_version_is_skipped(db: duckdb.DuckDBPyConnection) -> None:
    upsert(db, SOURCE, rows((1, "new", DAY_2)))
    assert upsert(db, SOURCE, rows((1, "old", DAY_1), (2, "b", DAY_1))) == 1
    assert contents(db) == [(1, "new"), (2, "b")]


def test_loads_without_rows(db: duckdb.DuckDBPyConnection) -> None:
    with pytest.raises(ValueError, match="columns aren't known"):
        upsert(db, SOURCE, pl.DataFrame([]))
    # The table exists after an empty first load, and takes its types from the first real rows.
    upsert(db, SOURCE, pl.DataFrame(schema=["id", "name", "updated_at"]))
    assert contents(db) == []
    upsert(db, SOURCE, rows((1, "a", DAY_1)))
    assert upsert(db, SOURCE, pl.DataFrame([])) == 0
    assert contents(db) == [(1, "a")]


LONG = 1234567890123456789


@pytest.mark.parametrize(
    ("column", "first", "second"),
    [
        ("amount", LONG, 1.5),
        ("amount", 1.5, LONG),
        ("id", 1, 2.5),
        ("id", "7", 7),
        ("seen_at", DAY_1, DAY_2.replace(tzinfo=UTC)),
        ("seen_at", DAY_1.replace(tzinfo=UTC), DAY_2),
    ],
)
def test_stops_rather_than_changing_values(
    db: duckdb.DuckDBPyConnection, column: str, first: object, second: object
) -> None:
    def batch(key: int, value: object) -> pl.DataFrame:
        return rows((key, "a", DAY_1)).with_columns(pl.lit(value).alias(column))

    upsert(db, SOURCE, batch(1, first))
    before = db.execute("select * from raw.things").fetchall()
    with pytest.raises(ValueError, match=f"things.{column}"):
        upsert(db, SOURCE, batch(2, second))
    assert db.execute("select * from raw.things").fetchall() == before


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
