"""Where data comes from. Add a source here and it lands in the `raw` schema.

`fetch` gets the newest cursor value already loaded (None on the first run) and returns
rows from that point on. Returning some rows twice is fine: loading replaces by key.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import polars as pl

from pipeline.config import ROOT


@dataclass(frozen=True)
class Source:
    name: str
    key: str
    cursor: str
    fetch: Callable[[datetime | None], pl.DataFrame]


def fetch_csv(name: str) -> Callable[[datetime | None], pl.DataFrame]:
    """Example source. For an API, build the DataFrame from `pipeline.http.fetch_pages`, and for
    a website, from `pipeline.scrape.scrape`.
    """

    def fetch(since: datetime | None) -> pl.DataFrame:
        path = ROOT / "sample_data" / f"{name}.csv"
        # Looks at every row before choosing types, because decimals can appear late in a file.
        rows = pl.read_csv(path, try_parse_dates=True, infer_schema_length=None)
        return rows if since is None else rows.filter(pl.col("updated_at") >= since)

    return fetch


SOURCES = [
    Source("customers", key="customer_id", cursor="updated_at", fetch=fetch_csv("customers")),
    Source("orders", key="order_id", cursor="updated_at", fetch=fetch_csv("orders")),
]
