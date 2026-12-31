# data-pipeline

Python loads raw data, dbt transforms it, DuckDB stores it.

- `pipeline/sources.py`: where data comes from. Add sources here
- `pipeline/http.py`: reads paginated APIs, with retries
- `pipeline/scrape.py`: reads websites page by page, following their robots.txt. Delete it if unused
- `pipeline/load.py`: inserts and updates rows in the `raw` schema
- `pipeline/run.py`: load, then dbt, then export
- `transform/models/staging/`: one view per source table: renames, types, cleanup only
- `transform/models/marts/`: finished tables. Each is exported to `data/exports/`
- `transform/models/**/*.yml` and `transform/tests/`: data tests
- `sample_data/`: example input, used by the tests
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- Re-running must be safe. Every source needs a unique `key` and a `cursor` column that increases
  when a row changes.
- If a column's type changes, `load.py` widens it when no value changes (whole numbers to decimals).
  Otherwise it stops: convert the column in `sources.py`.
- A row only replaces one with the same or an older `cursor` value.
- Rows deleted at the source are not removed here. If that matters, have the source mark them deleted.
- A scraped page that gives no rows is an error, not an empty result: the site has probably changed.
  `tests/test_scrape.py` shows a parser. Use the time of the visit as the `cursor`.
- Every model needs `unique` and `not_null` tests on its key. A failed test stops the export.
- Marts read from staging, never from `raw`.
- With DuckDB, use `fetchall()`, not `fetchone()`: a partly read result blocks the connection.

Run dbt alone with `uv run dbt build --project-dir transform --profiles-dir transform`.
Run `./check.sh` after changes.
