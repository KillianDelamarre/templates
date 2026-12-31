"""One-time local setup: creates .env, the database and its tables. Safe to re-run.

With --docker, Postgres runs in Docker instead of needing to be installed.
"""

import os
import re
import subprocess
import sys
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
    docker = "--docker" in sys.argv
    if docker:
        subprocess.run(["docker", "compose", "up", "--detach", "--wait", "db"], check=True)

    env = Path(".env")
    if not env.exists():
        name = tomllib.loads(Path("pyproject.toml").read_text())["project"]["name"]
        database = re.sub(r"[^a-z0-9]+", "_", name.lower())
        text = Path(".env.example").read_text().replace("__APP_NAME__", database)
        if docker:
            port = os.environ.get("DB_PORT", "5433")
            text = text.replace("localhost:5432", f"postgres:postgres@localhost:{port}")
        env.write_text(text)
        print("Created .env")

    from app.config import get_settings

    try:
        create_database(get_settings().database_url)
    except psycopg.OperationalError as error:
        raise SystemExit(
            f"Can't reach Postgres. Start it, set DATABASE_URL in .env, or delete .env and "
            f"run this again with --docker.\n{error}"
        ) from error
    subprocess.run(["alembic", "upgrade", "head"], check=True)
    print("Ready. Run: uv run uvicorn app.main:app --reload --timeout-graceful-shutdown 1")


if __name__ == "__main__":
    main()
