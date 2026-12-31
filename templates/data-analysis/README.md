# My App

Notebooks and a dashboard over local files. You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run streamlit run dashboard.py            # dashboard
uv run marimo edit notebooks/explore.py      # notebook
```

Put CSV or Parquet files in `data/`. Each becomes a SQL table named after the file. Files there stay
out of git, except the sample `orders.csv`.

Notebooks use [marimo](https://marimo.io): like Jupyter, but saved as plain Python files, and cells
rerun when something they depend on changes.

`./check.sh` runs every check.

The dashboard has no login. Before putting it online, place it behind one.
