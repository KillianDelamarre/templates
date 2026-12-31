# Scripts

Tools that run as they are. They need [uv](https://docs.astral.sh/uv/), which installs
what each script uses the first time you run it. Add `--help` to any of them for all its options.

| Script | What it does |
|---|---|
| `convert.py` | Convert between CSV, TSV, Excel, JSON, NDJSON and Parquet |
| `profile_data.py` | Describe a dataset: types, missing values, duplicates, unusual values |
| `compare.py` | Compare two versions of a dataset: added, removed and changed rows |
| `sql.py` | Run SQL on data files |
| `postgres.py` | Load a file into Postgres, or save a table or query to a file |
| `fetch_api.py` | Download every page of a JSON API |
| `find_duplicates.py` | List files with identical contents |
| `rename.py` | Rename many files at once, with a preview |

```sh
uv run scripts/profile_data.py orders.csv
uv run scripts/sql.py "select country, sum(amount) from orders group by all" orders.csv
uv run scripts/postgres.py load orders.csv orders --db postgresql://localhost/mydb
```

None of them replace a file unless you add `--force`. The data scripts read whole files into memory,
so for files larger than that, use DuckDB directly.

To copy a script into another project, take `files.py` too: the data scripts use it to read and write.

CSV files can use commas, semicolons, tabs or `|`, and numbers like `10,5` are understood.

Run the tests with `uv run scripts/test_scripts.py`. The Postgres test is skipped if it isn't running.
