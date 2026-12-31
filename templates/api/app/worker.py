"""Does the jobs that routes hand over with `enqueue`.  uv run python -m app.worker"""

import logging
import signal
import threading

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import app.main  # noqa: F401  Imports every module, so every job is known.
from app.db import get_engine
from app.jobs import run_next

log = logging.getLogger("jobs")
CHECK_EVERY_SECONDS = 1


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    stop = threading.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: stop.set())
    log.info("Waiting for jobs")
    while not stop.is_set():
        try:
            with Session(get_engine(), expire_on_commit=False) as db:
                found = run_next(db)
        except OperationalError as error:
            log.warning("Can't reach the database, trying again: %s", error.orig)
            found = False
        if not found:
            stop.wait(CHECK_EVERY_SECONDS)


if __name__ == "__main__":
    main()
