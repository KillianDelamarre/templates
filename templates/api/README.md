# My App

HTTP API with user accounts, admin roles, API keys and Postgres. You need [uv](https://docs.astral.sh/uv/), and either Postgres or Docker.

```sh
uv sync
uv run python -m scripts.setup          # creates .env, the database and its tables
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try it. Sign up, sign in, then click Authorize and paste
the token. Emails are printed in the terminal.

To make someone an admin, once they've signed up: `uv run python -m app.admin someone@example.com`

People send their token as `Authorization: Bearer <token>`. Programs send a key from `/api-keys` as
`X-API-Key`. Emailed links open `/verify-email` and `/reset-password` on your website (`APP_URL`), which
should send the link's token to the matching `/auth` route.

No Postgres installed? Add `--docker` to the setup command, which runs it in Docker.

To use a hosted database, run setup once, set `DATABASE_URL` in `.env`, and run it again. The URL
must start with `postgresql+psycopg://`.

`./check.sh` runs every check. Tests use a separate database whose name ends in `_test`.

## Deploy

The `Dockerfile` works on any host that runs containers. On GitHub, run the Release workflow from the
Actions tab to test the app and publish its image. Set `DATABASE_URL`, run the image once with
the command `alembic upgrade head`, and again after each database change. Then run it normally,
behind HTTPS. To try it all in Docker on your computer, run `docker compose --profile app up --build`.

Before real users arrive:

- To send emails, set `EMAIL_DELIVERY=smtp`, `EMAIL_FROM`, `APP_URL` and the `SMTP_` settings.
- Behind a proxy, set `FORWARDED_ALLOW_IPS` to its address. Otherwise all visitors share one sign-in limit.
- Changing a password signs out other devices but keeps API keys. The answer says how many still work, so
  your website can suggest checking them. Resetting a forgotten password deletes them.
- Signing in doesn't require a confirmed email. Check `user.email_verified_at` where that matters.
- If a website on another domain calls the API from the browser, add FastAPI's `CORSMiddleware`.
