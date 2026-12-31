# My App

Loads data from sources into a DuckDB file, transforms and tests it with dbt, and exports the
results as Parquet. You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run python -m pipeline.run
```

This runs on the sample data and writes `data/warehouse.duckdb` and `data/exports/*.parquet`.
The exports can go straight into the `data/` folder of a `data-analysis` project.

To use your own data, edit `pipeline/sources.py`, then the SQL in `transform/models/`.
There are helpers for APIs (`pipeline/http.py`) and for websites without one (`pipeline/scrape.py`).

`./check.sh` runs every check.

## Run it on a schedule

For example, every day at 6:00 with cron (use the path from `which uv`):

```
0 6 * * * cd /path/to/project && /path/to/uv run python -m pipeline.run >> data/run.log 2>&1
```

DuckDB allows one writer at a time, so close other programs that have the warehouse open for writing.
