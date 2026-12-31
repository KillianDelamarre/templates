import logging
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import pytest
from pydantic import ValidationError

from service import __main__ as service
from service.config import Settings
from service.work import work


@pytest.mark.parametrize(("limit", "level"), [(0.0001, "WARNING"), (100, "INFO")])
def test_warns_when_the_disk_is_nearly_full(
    limit: float, level: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    work(Settings(disk_limit_percent=limit))
    assert [record.levelname for record in caplog.records] == [level]


def test_keeps_going_after_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    stop, runs = threading.Event(), []

    def flaky(_: Settings) -> None:
        runs.append(1)
        if len(runs) == 3:
            stop.set()
        raise OSError("network is down")

    monkeypatch.setattr(service, "work", flaky)
    service.run(Settings(interval_seconds=0.01), stop)
    assert len(runs) == 3


def test_reports_to_systemd_and_stops_when_asked() -> None:
    # Socket paths have a short limit, which pytest's own temporary folders can exceed.
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:  # noqa: S108
        path = Path(folder) / "notify"
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as systemd:
            systemd.bind(str(path))
            systemd.settimeout(10)
            process = subprocess.Popen(  # noqa: S603
                [sys.executable, "-m", "service"], env={**os.environ, "NOTIFY_SOCKET": str(path)}
            )
            assert systemd.recv(100) == b"READY=1"
            assert systemd.recv(100) == b"WATCHDOG=1"
            process.send_signal(signal.SIGTERM)
            assert process.wait(timeout=5) == 0


def test_bad_settings_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(interval_seconds=0)
