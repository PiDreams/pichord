from __future__ import annotations

from app.formatting import format_duration, format_size, size_limit_label


def test_duration_formatting() -> None:
    assert format_duration(0) == "0:00"
    assert format_duration(9.4) == "0:09"
    assert format_duration(65) == "1:05"
    assert format_duration(3725) == "1:02:05"


def test_size_formatting() -> None:
    assert format_size(512) == "512 B"
    assert format_size(1536) == "1.5 KB"
    assert format_size(100 * 1024 * 1024) == "100.0 MB"


def test_limit_label() -> None:
    assert size_limit_label() == "100.0 MB"
