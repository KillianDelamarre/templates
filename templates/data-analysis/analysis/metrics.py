"""What each number means, defined once. Notebooks and the dashboard both use these."""

from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import polars as pl

from analysis.data import query


@dataclass(frozen=True)
class Filters:
    start: date
    end: date  # included
    countries: list[str]


# Revenue only counts paid orders.
PAID = """
    status = 'paid'
    and cast(ordered_at as date) between $start and $end
    and list_contains($countries, country)
"""


def available_filters(data_dir: Path | None = None) -> Filters:
    """The widest filters the data supports."""
    row = query(
        """
        select
            min(cast(ordered_at as date)) as start,
            max(cast(ordered_at as date)) as end,
            list_sort(list(distinct country)) as countries
        from orders
        """,
        data_dir=data_dir,
    ).row(0, named=True)
    return Filters(**row)


def summary(filters: Filters, data_dir: Path | None = None) -> dict[str, float | None]:
    """repeat_rate: the share of customers with more than one paid order in the period."""
    return query(
        f"""
        with customers as (
            select customer_id, count(*) as orders, sum(amount) as revenue
            from orders where {PAID} group by customer_id
        )
        select
            coalesce(sum(revenue), 0) as revenue,
            coalesce(sum(orders), 0) as orders,
            count(*) as customers,
            sum(revenue) / sum(orders) as average_order,
            avg(case when orders > 1 then 1.0 else 0.0 end) as repeat_rate
        from customers
        """,  # noqa: S608
        asdict(filters),
        data_dir,
    ).row(0, named=True)


def monthly_revenue(filters: Filters, data_dir: Path | None = None) -> pl.DataFrame:
    """One row per month, including months without orders."""
    return query(
        f"""
        with months as (
            select cast(unnest(generate_series(
                date_trunc('month', $start::date), $end::date, interval 1 month
            )) as date) as month
        ),
        revenue as (
            select cast(date_trunc('month', ordered_at) as date) as month, sum(amount) as revenue
            from orders where {PAID} group by all
        )
        select month, coalesce(revenue, 0) as revenue
        from months left join revenue using (month)
        order by month
        """,  # noqa: S608
        asdict(filters),
        data_dir,
    )


def revenue_by_country(filters: Filters, data_dir: Path | None = None) -> pl.DataFrame:
    return query(
        f"""
        select country, sum(amount) as revenue
        from orders where {PAID} group by country order by revenue desc
        """,  # noqa: S608
        asdict(filters),
        data_dir,
    )
