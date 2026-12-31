"""What the service does each time. This example warns when a disk is nearly full: replace it."""

import logging
import shutil

from service.config import Settings

log = logging.getLogger(__name__)


def work(settings: Settings) -> None:
    disk = shutil.disk_usage(settings.disk_path)
    percent = 100 * disk.used / disk.total
    if percent >= settings.disk_limit_percent:
        log.warning("%s is %.0f%% full", settings.disk_path, percent)
    else:
        log.info("%s is %.0f%% full, which is fine", settings.disk_path, percent)
