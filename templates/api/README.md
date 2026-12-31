# My App

HTTP API with Postgres. You need [uv](https://docs.astral.sh/uv/), and either Postgres or Docker.

```sh
uv sync
uv run python -m scripts.setup          # creates .env, the database and its tables
uv run python -m app.auth create "me"   # prints an API key
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try it. Click Authorize and paste the key.

No Postgres installed? Add `--docker` to the setup command, which runs it in Docker.

To use a hosted database, run setup once, set `DATABASE_URL` in `.env`, and run it again. The URL
must start with `postgresql+psycopg://`.

`./check.sh` runs every check. Tests use a separate database whose name ends in `_test`.

## Deploy

The `Dockerfile` works on any host that runs containers. On GitHub, run the Release workflow from the
Actions tab to test the app and publish its image. Set `DATABASE_URL`, run the image once with
the command `alembic upgrade head`, and again after each database change. Then run it normally,
behind HTTPS. To try it all in Docker on your computer, run `docker compose --profile app up --build`.

There is no rate limiting or CORS setup: add them if the public or a browser app will call it directly.
