from datetime import date
from pathlib import Path

import polars as pl
import pytest

from analysis import metrics
from analysis.data import query

ORDERS = """order_id,customer_id,country,status,amount,ordered_at
1,1,France,paid,10.00,2026-01-01T00:00:00
2,1,France,paid,20.00,2026-03-31T23:59:00
3,2,Spain,paid,30.00,2026-01-15T12:00:00
4,2,Spain,refunded,99.00,2026-01-16T12:00:00
5,3,Spain,pending,99.00,2026-02-01T12:00:00
"""
EVERYTHING = metrics.Filters(date(2026, 1, 1), date(2026, 3, 31), ["France", "Spain"])


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    (tmp_path / "orders.csv").write_text(ORDERS)
    return tmp_path


def test_available_filters_cover_the_data(data_dir: Path) -> None:
    assert metrics.available_filters(data_dir) == EVERYTHING


def test_summary_counts_only_paid_orders(data_dir: Path) -> None:
    assert metrics.summary(EVERYTHING, data_dir) == {
        "revenue": 60,
        "orders": 3,
        "customers": 2,
        "average_order": 20,
        "repeat_rate": 0.5,
    }


def test_summary_without_orders(data_dir: Path) -> None:
    nothing = metrics.Filters(date(2026, 2, 1), date(2026, 2, 28), ["France"])
    assert metrics.summary(nothing, data_dir)["orders"] == 0


def test_months_without_orders_show_zero(data_dir: Path) -> None:
    assert metrics.monthly_revenue(EVERYTHING, data_dir).rows() == [
        (date(2026, 1, 1), 40),
        (date(2026, 2, 1), 0),
        (date(2026, 3, 1), 20),
    ]


def test_filters_apply_to_country_and_dates(data_dir: Path) -> None:
    january = metrics.Filters(date(2026, 1, 1), date(2026, 1, 31), ["France"])
    assert metrics.revenue_by_country(january, data_dir).rows() == [("France", 10)]


def test_parquet_files_are_tables_too(data_dir: Path) -> None:
    pl.DataFrame({"n": [1, 2]}).write_parquet(data_dir / "numbers.parquet")
    assert query("select sum(n) from numbers", data_dir=data_dir).item() == 3
