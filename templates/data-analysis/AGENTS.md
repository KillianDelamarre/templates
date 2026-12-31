# data-analysis

DuckDB, Polars, marimo notebooks and a Streamlit dashboard.

- `data/`: input files. `data/orders.csv` is the table `orders`
- `analysis/data.py`: `query(sql, params)` returns a Polars DataFrame
- `analysis/metrics.py`: what each number means. Notebooks and the dashboard both use it
- `analysis/charts.py`: Altair charts
- `dashboard.py`: the Streamlit app
- `notebooks/`: marimo notebooks. They're Python files, so edit them directly
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- Define a metric once, in `metrics.py`, with a test in `tests/test_metrics.py`. Don't recompute it
  in a notebook or the dashboard.
- Pass values as `$name` parameters, never by building them into the SQL.
- In a marimo notebook, each variable can be defined in only one cell.
- Charts have one y-axis, and one color unless color carries meaning.

Run `./check.sh` after changes. It also runs the dashboard and every notebook.
