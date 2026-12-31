import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    from analysis import charts, metrics
    from analysis.data import query

    return charts, metrics, mo, query


@app.cell
def _(mo):
    mo.md("""
    # Explore the data

    Every CSV or Parquet file in `data/` is a table with the same name.
    """)
    return


@app.cell
def _(query):
    query("select * from orders limit 10")
    return


@app.cell
def _(query):
    query("""
        select
            count(*) as rows,
            count(distinct order_id) as distinct_orders,
            count(*) filter (amount is null) as missing_amounts,
            min(ordered_at) as first_order,
            max(ordered_at) as last_order
        from orders
    """)
    return


@app.cell
def _(charts, metrics):
    filters = metrics.available_filters()
    charts.monthly_line(metrics.monthly_revenue(filters))
    return


if __name__ == "__main__":
    app.run()
