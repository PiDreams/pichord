from __future__ import annotations

from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def is_loopback(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in LOOPBACK_HOSTS


def normalise_service_url(url: str) -> str:
    text = str(url or "").strip().rstrip("/")
    if not text:
        raise ValueError("Enter the sharing service address.")
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("The sharing address must be a full URL.")
    if parsed.scheme != "https" and not is_loopback(text):
        raise ValueError("The sharing service must use HTTPS.")
    if parsed.query or parsed.fragment:
        raise ValueError("The sharing address cannot include a query or fragment.")
    return text
