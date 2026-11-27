from __future__ import annotations

from typing import Any

from app.input.keymap import PAD_IDS, PAD_KEYS


def clean_key(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) != 1 or text.isspace() or not text.isprintable():
        return ""
    return text.lower()


def clean_map(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    cleaned: dict[str, str] = {}
    used: set[str] = set()
    for pad_id in PAD_IDS:
        if pad_id not in value:
            continue
        key = clean_key(value[pad_id])
        if key and key in used:
            continue
        cleaned[pad_id] = key
        if key:
            used.add(key)
    return cleaned


def bindings(stored: Any) -> dict[str, str]:
    saved = clean_map(stored)
    result: dict[str, str] = {}
    used: set[str] = set()
    for pad_id in PAD_IDS:
        key = saved[pad_id] if pad_id in saved else PAD_KEYS[pad_id]
        if key and key not in used:
            result[pad_id] = key
            used.add(key)
    return result
