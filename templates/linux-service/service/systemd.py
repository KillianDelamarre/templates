"""Tells systemd, the Linux service manager, how the service is doing. Does nothing elsewhere."""

import os
import socket


def notify(message: str) -> None:
    """READY=1 once started, WATCHDOG=1 regularly so that a frozen service gets restarted."""
    address = os.environ.get("NOTIFY_SOCKET")
    if not address:
        return
    if address.startswith("@"):
        address = "\0" + address[1:]
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as connection:
        connection.sendto(message.encode(), address)
