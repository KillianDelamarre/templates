"""API keys. Clients send theirs in the X-API-Key header.

Create one:  uv run python -m app.auth create "my client"
Revoke one:  uv run python -m app.auth revoke <id>
"""

import argparse
import hashlib
import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Db, get_engine
from app.models import ApiKey

header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_key(key: str) -> str:
    # Keys are long and random, so a fast hash is enough (unlike for passwords).
    return hashlib.sha256(key.encode()).hexdigest()


def create_key(db: Session, name: str) -> tuple[ApiKey, str]:
    """Returns the record and the key itself, which can't be shown again."""
    key = secrets.token_urlsafe(32)
    record = ApiKey(name=name, key_hash=hash_key(key))
    db.add(record)
    db.commit()
    return record, key


def revoke_key(db: Session, key_id: int) -> bool:
    record = db.get(ApiKey, key_id)
    if record is None:
        return False
    record.revoked_at = datetime.now(UTC)
    db.commit()
    return True


def require_key(db: Db, key: Annotated[str | None, Depends(header)]) -> ApiKey:
    if key:
        query = select(ApiKey).where(ApiKey.key_hash == hash_key(key), ApiKey.revoked_at.is_(None))
        if record := db.scalar(query):
            return record
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid API key")


CurrentKey = Annotated[ApiKey, Depends(require_key)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage API keys")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create").add_argument("name")
    commands.add_parser("revoke").add_argument("id", type=int)
    args = parser.parse_args()

    with Session(get_engine()) as db:
        if args.command == "create":
            record, key = create_key(db, args.name)
            print(f"Key {record.id} for {record.name}. Save it now, it won't be shown again:")
            print(key)
        elif revoke_key(db, args.id):
            print(f"Revoked key {args.id}")
        else:
            raise SystemExit(f"No key with id {args.id}")


if __name__ == "__main__":
    main()
