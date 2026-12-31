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


def match_columns(db: duckdb.DuckDBPyConnection, source: Source) -> None:
    """Makes room for the batch: adds new columns, and widens types, such as whole numbers to
    decimals. Stops if that would change a value, rather than saving something wrong.
    """
    table, existing = f"raw.{quote(source.name)}", table_columns(db, source.name)
    for name, new, *_ in db.execute("describe select * from batch").fetchall():
        column, old = quote(name), existing.get(name)
        if old is None:
            db.execute(f"alter table {table} add column {column} {new}")
            continue
        # A text column can hold anything, but as a key "7" and 7 would become different rows.
        if old == new or (old == "VARCHAR" and name != source.key):
            continue

        wider = common_type(db, old, new)
        if wider is None or (name == source.key and wider != old):
            raise ValueError(
                f"{source.name}.{name} was {old} but is now {new}. "
                "Convert it in pipeline/sources.py so it's always the same."
            )
        if wider in ("DOUBLE", "FLOAT"):
            for rows in (table, "batch"):
                changed = f"try_cast({column}::{wider} as {old if rows == table else new})"
                query = f"select 1 from {rows} where {changed} is distinct from {column} limit 1"  # noqa: S608
                if db.execute(query).fetchall():
                    raise ValueError(
                        f"{source.name}.{name} mixes decimals with numbers too long to store as "
                        "decimals. Convert it to text in pipeline/sources.py."
                    )
        if wider != old:
            db.execute(f"alter table {table} alter {column} type {wider}")


def common_type(db: duckdb.DuckDBPyConnection, old: str, new: str) -> str | None:
    """The type that fits both, or None. "NULL" is the type of a column that's been empty so far."""
    zoned = "TIMESTAMP WITH TIME ZONE"
    if zoned in (old, new) and '"NULL"' not in (old, new):
        return None  # Converting would read plain times in this computer's time zone.
    try:
        query = f"select typeof(coalesce(null::{old}, null::{new}))"  # noqa: S608
        return db.execute(query).fetchall()[0][0]
    except duckdb.BinderException:
        return None


def last_cursor(db: duckdb.DuckDBPyConnection, source: Source) -> datetime | None:
    if not table_columns(db, source.name):
        return None
    query = f"select max({quote(source.cursor)}) from raw.{quote(source.name)}"  # noqa: S608
    # fetchall, not fetchone: DuckDB refuses new work while a result is only partly read.
    return db.execute(query).fetchall()[0][0]


def upsert(db: duckdb.DuckDBPyConnection, source: Source, rows: pl.DataFrame) -> int:
    """Adds new rows and replaces older versions, in one transaction. Returns how many it wrote."""
    exists = bool(table_columns(db, source.name))
    if rows.is_empty() and exists:
        return 0
    if not rows.columns:
        raise ValueError(
            f"{source.name}: the first load has no rows, so its columns aren't known. "
            "Give them in pipeline/sources.py: pl.DataFrame(rows, schema={...})"
        )
    for column in (source.key, source.cursor):
        if rows[column].null_count():
            raise ValueError(f"{source.name}: some rows have no {column}")
    # If a batch holds several versions of a row, keep the newest.
    rows = rows.sort(source.cursor).unique(source.key, keep="last", maintain_order=True)

    table = f"raw.{quote(source.name)}"
    key, cursor = quote(source.key), quote(source.cursor)
    db.register("batch", rows)
    db.begin()
    try:
        db.execute("create schema if not exists raw")
        # A table without rows may have the wrong types, because there was nothing to go by.
        if not exists or not db.execute(f"select 1 from {table} limit 1").fetchall():  # noqa: S608
            db.execute(
                f"create or replace table {table} as "  # noqa: S608
                "select *, now() as _loaded_at from batch limit 0"
            )
        match_columns(db, source)
        # Rows that are already newer in the table stay, and their late versions are skipped.
        db.execute(
            f"delete from {table} as old using batch as new "  # noqa: S608
            f"where old.{key} = new.{key} and coalesce(old.{cursor} <= new.{cursor}, true)"
        )
        written = db.execute(
            f"insert into {table} by name select *, now() as _loaded_at from batch "  # noqa: S608
            f"where {key} not in (select {key} from {table})"
        ).fetchall()[0][0]
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.unregister("batch")
    return written


def load_source(db: duckdb.DuckDBPyConnection, source: Source) -> int:
    return upsert(db, source, source.fetch(last_cursor(db, source)))
