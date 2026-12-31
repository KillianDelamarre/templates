"""Query the files in data/ with SQL. Each CSV or Parquet file is a table named after the file."""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import duckdb
import polars as pl

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).parent.parent / "data"))


def query(
    sql: str, params: Mapping[str, Any] | None = None, data_dir: Path | None = None
) -> pl.DataFrame:
    """Runs SQL and returns a DataFrame. Pass values as $name parameters, never inside the SQL."""
    with duckdb.connect() as db:
        for path in sorted((data_dir or DATA_DIR).iterdir()):
            if path.suffix == ".csv":
                db.read_csv(str(path)).create_view(path.stem)
            elif path.suffix == ".parquet":
                db.read_parquet(str(path)).create_view(path.stem)
        return db.sql(sql, params=dict(params) if params else None).pl()
