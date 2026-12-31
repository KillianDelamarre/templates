"""Runs the whole pipeline: load sources, build and test models with dbt, export the results.

uv run python -m pipeline.run
"""

import logging
import os
import subprocess

import duckdb

from pipeline.config import ROOT, Settings
from pipeline.load import load_source, quote
from pipeline.sources import SOURCES

log = logging.getLogger("pipeline")


def load(settings: Settings) -> None:
    settings.warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(settings.warehouse_path)) as db:
        for source in SOURCES:
            log.info("Loaded %s rows into raw.%s", load_source(db, source), source.name)


def transform(settings: Settings) -> None:
    """Builds the models and runs their tests. Raises if any test fails."""
    project = str(ROOT / "transform")
    subprocess.run(  # noqa: S603
        ["dbt", "build", "--project-dir", project, "--profiles-dir", project],  # noqa: S607
        env={**os.environ, "WAREHOUSE_PATH": str(settings.warehouse_path.resolve())},
        check=True,
    )


def export(settings: Settings) -> None:
    """Writes each mart to a Parquet file for dashboards and notebooks."""
    settings.export_dir.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(settings.warehouse_path), read_only=True) as db:
        tables = db.execute(
            "select table_name from information_schema.tables where table_schema = 'marts'"
        ).fetchall()
        for (table,) in tables:
            path = settings.export_dir / f"{table}.parquet"
            db.table(f"marts.{quote(table)}").write_parquet(str(path))
            log.info("Exported %s", path)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = Settings()
    load(settings)
    try:
        transform(settings)
    except subprocess.CalledProcessError as error:
        raise SystemExit("dbt failed, so nothing was exported. See its output above.") from error
    export(settings)


if __name__ == "__main__":
    main()
