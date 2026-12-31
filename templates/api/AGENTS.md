# api

FastAPI, SQLAlchemy and Postgres.

- `app/main.py`: the app and its routers
- `app/config.py`: settings. Also add new ones to `.env.example`
- `app/models.py`: database tables
- `app/auth.py`: who is making the request: `CurrentUser`, `SignedIn` or `Admin`
- `app/accounts.py`, `app/api_keys.py`, `app/admin.py`: account, key and admin routes
- `app/security.py`: password hashing, logins and one-time links. Only hashes are stored
- `app/rate_limit.py`: `limit()`, for routes that could be abused
- `app/email.py`: `send_email()`. Prints to the terminal unless `EMAIL_DELIVERY=smtp`
- `app/jobs.py`: `enqueue()`, for work that's slow or should happen later. `app/worker.py` does it
- `app/events.py`: `publish()` sends live updates to a user's open pages, at `/events`
- `app/items.py`: example resource. Copy its shape for new ones, then delete it and
  `tests/test_items.py` (keep its health and migration tests)
- `migrations/`: database changes (Alembic)
- `tests/`: run against real Postgres; each test is rolled back
- `Dockerfile` and `compose.yaml`: for deploying, and for Postgres without installing it
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` publishes the Docker image, by hand

Rules:

- Every route takes `CurrentUser`, `SignedIn` or `Admin`, and filters by the user's id. Return 404, not
  403, for someone else's data. A test fails if a route is public but not on its list.
- Before changing a user's password, role or tokens, lock their row (`with_for_update`), as existing code
  does. `tests/test_races.py` checks what happens when two requests overlap.
- Routes that change the account itself use `SignedIn`, so a leaked API key can't take it over.
- To change a table, edit `models.py`, run `uv run alembic revision --autogenerate -m "what changed"`,
  read the new file, then run `uv run alembic upgrade head`. Never edit a migration already applied.
- Routes are plain `def`, because the database calls are blocking. Don't make them `async def`. The
  one exception is the stream in `events.py`, which lets go of its database connection first.
- Jobs are functions marked `@job`, as in `items.py`. They don't commit: the worker does that. A job may run
  again after a failure or after 10 minutes, so anything outside the database, such as a payment, must
  be safe to repeat.
- Live updates can be missed. They tell a page to load its data again, and never carry the only copy.

Run `./check.sh` after changes.
