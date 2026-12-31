"""Loads source rows into DuckDB. Re-running never creates duplicates."""

from datetime import datetime

import duckdb
import polars as pl

from pipeline.sources import Source


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def table_columns(db: duckdb.DuckDBPyConnection, name: str) -> dict[str, str]:
    """The type of each column. Empty if the table doesn't exist."""
    rows = db.execute(
        "select column_name, data_type from information_schema.columns "
        "where table_schema = 'raw' and table_name = ?",
        [name],
    ).fetchall()
    return dict(rows)


def match_columns(db: duckdb.DuckDBPyConnection, name: str) -> None:
    """Makes room for the batch: adds new columns, and widens types that would lose detail.

    Without this, 10.75 would be rounded to 11 in a column that only held whole numbers so far.
    """
    table, existing = f"raw.{quote(name)}", table_columns(db, name)
    for column, kind, *_ in db.execute("describe select * from batch").fetchall():
        current = existing.get(column)
        if current is None:
            db.execute(f"alter table {table} add column {quote(column)} {kind}")
        elif current not in (kind, "VARCHAR"):
            # The type that fits both. DuckDB stops here if there is none, such as text and dates.
            query = f"select typeof(coalesce(null::{current}, null::{kind}))"  # noqa: S608
            wider = db.execute(query).fetchall()[0][0]
            if wider != current:
                db.execute(f"alter table {table} alter {quote(column)} type {wider}")


def last_cursor(db: duckdb.DuckDBPyConnection, source: Source) -> datetime | None:
    if not table_columns(db, source.name):
        return None
    query = f"select max({quote(source.cursor)}) from raw.{quote(source.name)}"  # noqa: S608
    # fetchall, not fetchone: DuckDB refuses new work while a result is only partly read.
    return db.execute(query).fetchall()[0][0]


def upsert(db: duckdb.DuckDBPyConnection, source: Source, rows: pl.DataFrame) -> int:
    """Replaces rows that share a key, in one transaction. Returns the number of rows written."""
    if rows[source.key].null_count():
        raise ValueError(f"{source.name}: some rows have no {source.key}")
    # If a batch holds several versions of a row, keep the newest.
    rows = rows.sort(source.cursor).unique(source.key, keep="last", maintain_order=True)
    if rows.is_empty():
        return 0

    table, key = f"raw.{quote(source.name)}", quote(source.key)
    db.register("batch", rows)
    db.begin()
    try:
        db.execute("create schema if not exists raw")
        db.execute(
            f"create table if not exists {table} as "  # noqa: S608
            "select *, now() as _loaded_at from batch limit 0"
        )
        match_columns(db, source.name)
        db.execute(f"delete from {table} where {key} in (select {key} from batch)")  # noqa: S608
        db.execute(f"insert into {table} by name select *, now() as _loaded_at from batch")  # noqa: S608
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.unregister("batch")
    return rows.height


def load_source(db: duckdb.DuckDBPyConnection, source: Source) -> int:
    return upsert(db, source, source.fetch(last_cursor(db, source)))
