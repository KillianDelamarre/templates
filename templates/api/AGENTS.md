# api

FastAPI, SQLAlchemy and Postgres.

- `app/main.py`: the app and its routers
- `app/config.py`: settings. Also add new ones to `.env.example`
- `app/models.py`: database tables
- `app/auth.py`: API keys, stored hashed. `CurrentKey` in a route requires one
- `app/items.py`: example resource. Copy its shape for new ones, then delete it (update `tests/test_api.py` too)
- `migrations/`: database changes (Alembic)
- `tests/`: run against real Postgres; each test is rolled back
- `Dockerfile` and `compose.yaml`: for deploying, and for Postgres without installing it
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` publishes the Docker image, by hand

Rules:

- Every route except `/health` takes `CurrentKey` and filters by `key.id`. Return 404, not 403, for
  someone else's data.
- To change a table, edit `models.py`, run `uv run alembic revision --autogenerate -m "what changed"`,
  read the new file, then run `uv run alembic upgrade head`. Never edit a migration already applied.
- Routes are plain `def`, because the database calls are blocking. Don't make them `async def`.

Run `./check.sh` after changes.
