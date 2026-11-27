from __future__ import annotations

import socket

DEFAULT_HOST = "1.1.1.1"
DEFAULT_PORT = 53


def is_online(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False
