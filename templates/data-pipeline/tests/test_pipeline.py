"""Runs the real pipeline, dbt included, on the sample data in a temporary folder."""

import subprocess
from pathlib import Path

import duckdb
import polars as pl
import pytest

from pipeline.config import Settings
from pipeline.run import export, load, transform


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(warehouse_path=tmp_path / "test.duckdb", export_dir=tmp_path / "exports")


def test_rerunning_gives_the_same_result(settings: Settings) -> None:
    results = []
    for _ in range(2):
        load(settings)
        transform(settings)
        export(settings)
        results.append(pl.read_parquet(settings.export_dir / "daily_revenue.parquet"))
    assert results[0].equals(results[1])

    orders = pl.read_csv("sample_data/orders.csv").filter(pl.col("status") == "paid")
    assert float(results[0]["revenue"].sum()) == pytest.approx(orders["amount"].sum())


def test_bad_data_stops_the_pipeline(settings: Settings) -> None:
    load(settings)
    with duckdb.connect(str(settings.warehouse_path)) as db:
        db.execute("update raw.orders set status = 'mystery' where order_id = 1")
    with pytest.raises(subprocess.CalledProcessError):
        transform(settings)
