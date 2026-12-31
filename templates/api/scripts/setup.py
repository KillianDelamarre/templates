"""One-time local setup: creates .env, the database and its tables. Safe to re-run."""

import re
import subprocess
import tomllib
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy import make_url


def create_database(database_url: str) -> None:
    """Creates a local database if it's missing. Hosted ones already exist."""
    url = make_url(database_url)
    if url.host not in ("localhost", "127.0.0.1") or not url.database:
        return
    admin = url.set(drivername="postgresql", database="postgres")
    with psycopg.connect(admin.render_as_string(hide_password=False), autocommit=True) as conn:
        found = conn.execute("select 1 from pg_database where datname = %s", [url.database])
        if found.fetchone() is None:
            conn.execute(sql.SQL("create database {}").format(sql.Identifier(url.database)))
            print(f"Created database {url.database}")


def main() -> None:
    env = Path(".env")
    if not env.exists():
        name = tomllib.loads(Path("pyproject.toml").read_text())["project"]["name"]
        database = re.sub(r"[^a-z0-9]+", "_", name.lower())
        env.write_text(Path(".env.example").read_text().replace("__APP_NAME__", database))
        print("Created .env")

    from app.config import get_settings

    try:
        create_database(get_settings().database_url)
    except psycopg.OperationalError as error:
        raise SystemExit(
            f"Can't reach Postgres. Start it, or set DATABASE_URL in .env.\n{error}"
        ) from error
    subprocess.run(["alembic", "upgrade", "head"], check=True)
    print("Ready. Run: uv run uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
