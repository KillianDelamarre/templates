"""Runs the work repeatedly until stopped, or just once with --once.

uv run python -m service [--once]
"""

import argparse
import logging
import signal
import threading

from service.config import Settings
from service.systemd import notify
from service.work import work

log = logging.getLogger("service")
HEARTBEAT_SECONDS = 20  # Well under WatchdogSec in deploy/always.service.


def run(settings: Settings, stop: threading.Event) -> None:
    notify("READY=1")
    while not stop.is_set():
        notify("WATCHDOG=1")
        try:
            work(settings)
        except Exception:
            # One failure, such as a network problem, shouldn't end the service.
            log.exception("This run failed. Trying again in %g seconds", settings.interval_seconds)
        remaining = settings.interval_seconds
        while remaining > 0 and not stop.wait(min(remaining, HEARTBEAT_SECONDS)):
            notify("WATCHDOG=1")
            remaining -= HEARTBEAT_SECONDS
    log.info("Stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the service")
    parser.add_argument("--once", action="store_true", help="Do the work once, then exit")
    args = parser.parse_args()
    # systemd adds the time to each line itself.
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = Settings()
    if args.once:
        work(settings)
        return

    stop = threading.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: stop.set())
    run(settings, stop)


if __name__ == "__main__":
    main()
