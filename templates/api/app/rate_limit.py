"""Limits repeated attempts. Counts live in Postgres, so they hold across several servers."""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request, status
from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import RateLimit
from app.security import hash_secret


def allow(db: Session, name: str, limit: int, window: timedelta) -> bool:
    """Counts an attempt and says whether it's within the limit."""
    now = datetime.now(UTC)
    db.execute(delete(RateLimit).where(RateLimit.resets_at < now - timedelta(days=1)))
    expired = RateLimit.resets_at <= now
    new = insert(RateLimit).values(key=hash_secret(name), count=1, resets_at=now + window)
    count = db.scalar(
        new.on_conflict_do_update(
            index_elements=[RateLimit.key],
            set_={
                "count": case((expired, 1), else_=RateLimit.count + 1),
                "resets_at": case((expired, new.excluded.resets_at), else_=RateLimit.resets_at),
            },
        ).returning(RateLimit.count)
    )
    # Saved now, so an attempt counts even if the request then fails.
    db.commit()
    return count is not None and count <= limit


def limit(db: Session, name: str, limit: int, window: timedelta) -> None:
    if not allow(db, name, limit, window):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many attempts. Try again later.",
            headers={"Retry-After": str(int(window.total_seconds()))},
        )


def client_ip(request: Request) -> str:
    """Behind a proxy, set FORWARDED_ALLOW_IPS, or everyone appears to share one address."""
    return request.client.host if request.client else "unknown"
