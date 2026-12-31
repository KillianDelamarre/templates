# My App

HTTP API with Postgres. You need [uv](https://docs.astral.sh/uv/) and Postgres.

```sh
uv sync
uv run python -m scripts.setup          # creates .env, the database and its tables
uv run python -m app.auth create "me"   # prints an API key
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try it. Click Authorize and paste the key.

To use a hosted database, run setup once, set `DATABASE_URL` in `.env`, and run it again. The URL
must start with `postgresql+psycopg://`.

`./check.sh` runs every check. Tests use a separate database whose name ends in `_test`.

## Deploy

Set `DATABASE_URL`, run `uv run alembic upgrade head`, then start
`uv run uvicorn app.main:app --host 0.0.0.0 --port 8000` behind HTTPS. There is no rate limiting
or CORS setup: add them if the public or a browser app will call it directly.
