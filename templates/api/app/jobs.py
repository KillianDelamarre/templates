"""Work that's too slow for a request, or that should happen later. Kept in Postgres, and done by
`uv run python -m app.worker`, which can run on several computers at once.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import Job

log = logging.getLogger("jobs")

MAX_ATTEMPTS = 5
# A job still unfinished after this long is given to another worker, as the first one probably died.
TIME_LIMIT = timedelta(minutes=10)

JOBS: dict[str, Callable[..., None]] = {}


def job[**P](function: Callable[P, None]) -> Callable[P, None]:
    """Makes a function usable with `enqueue`. It takes a session, then values that fit in JSON."""
    JOBS[function.__name__] = function
    return function


def enqueue(
    db: Session, function: Callable[..., None], run_at: datetime | None = None, **data: object
) -> None:
    """Saved when the caller commits, so a job never starts for a change that didn't happen."""
    db.add(Job(name=function.__name__, data=data, run_at=run_at or datetime.now(UTC)))


def run_next(db: Session) -> bool:
    """Runs one job that's due. Returns False if there was none."""
    now = datetime.now(UTC)
    due = select(Job).where(Job.run_at <= now, Job.failed_at.is_(None))
    # Skips jobs that another worker is picking up at this moment.
    found = db.scalar(due.order_by(Job.run_at).limit(1).with_for_update(skip_locked=True))
    if found is None:
        db.rollback()
        return False
    if found.attempts >= MAX_ATTEMPTS:
        found.failed_at, found.error = now, found.error or "The worker stopped each time"
        db.commit()
        return True

    found.attempts += 1
    found.run_at = now + TIME_LIMIT
    name, data, attempt = found.name, found.data, found.attempts
    # Only true while no other worker has taken the job over.
    mine = (Job.id == found.id, Job.attempts == attempt)
    db.commit()
    try:
        JOBS[name](db, **data)
        # In the same transaction as the job's own changes, so they're saved exactly once.
        if db.scalar(delete(Job).where(*mine).returning(Job.id)) is None:
            raise TimeoutError("Took too long, so another worker has it now")
        db.commit()
        log.info("Finished %s", name)
    except Exception as error:
        db.rollback()
        log.exception("%s failed, attempt %s of %s", name, attempt, MAX_ATTEMPTS)
        values = {
            "error": repr(error)[:1000],
            "run_at": datetime.now(UTC) + timedelta(seconds=10 * 4 ** (attempt - 1)),
            "failed_at": datetime.now(UTC) if attempt >= MAX_ATTEMPTS else None,
        }
        db.execute(update(Job).where(*mine).values(values))
        db.commit()
    return True
