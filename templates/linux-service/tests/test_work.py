"""Tests the example in service/work.py. Replace both together."""

import logging

import pytest

from service.config import Settings
from service.work import work


@pytest.mark.parametrize(("limit", "level"), [(0.0001, "WARNING"), (100, "INFO")])
def test_warns_when_the_disk_is_nearly_full(
    limit: float, level: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    work(Settings(disk_limit_percent=limit))
    assert [record.levelname for record in caplog.records] == [level]
