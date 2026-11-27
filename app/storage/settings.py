from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.audio import soundfont
from app.audio.effects import DEFAULT_CUTOFF, DEFAULT_STATE, EFFECTS, FILTER_KINDS
from app.audio.synth import PARAMS as SYNTH_PARAMS
from app.audio.synth import VOICES as SYNTH_VOICES
from app.input.hotkeys import clean_map
from app.sharing.urls import normalise_service_url

SETTINGS_VERSION = 1
THEMES = ("mocha", "mist", "midnight")
SORT_FIELDS = ("name", "date", "size", "duration")
ENGINE_VOICES = ("samples", "SoundFont", *SYNTH_VOICES)
INSTRUMENTS = len(soundfont.INSTRUMENTS)

DEFAULTS: dict[str, Any] = {
    "version": SETTINGS_VERSION,
    "master_volume": 0.8,
    "engine_voice": "samples",
    "soundfont": "",
    "soundfont_preset": 0,
    "synth": {},
    "effects": dict(DEFAULT_STATE),
    "effect_order": list(EFFECTS),
    "effect_filter": "off",
    "effect_cutoff": DEFAULT_CUTOFF,
    "theme": "mocha",
    "boot_animation": True,
    "reduce_motion": False,
    "keyboard_map": {},
    "sort_field": "name",
    "sharing_enabled": False,
    "sharing_url": "",
    "sharing_token": "",
}


class SettingsError(Exception):
    pass


def _as_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return default


def _as_volume(value: Any, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number != number:
        return default
    return max(0.0, min(1.0, number))


def _as_choice(value: Any, choices: tuple[str, ...], default: str) -> str:
    return value if isinstance(value, str) and value in choices else default


def _as_index(value: Any, count: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return number if 0 <= number < count else 0


def _as_text(value: Any, default: str = "") -> str:
    if isinstance(value, str):
        return value.strip()
    return default


def _as_effects(value: Any) -> dict[str, float]:
    state = dict(DEFAULT_STATE)
    if not isinstance(value, dict):
        return state
    for name in EFFECTS:
        number = value.get(name)
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            continue
        try:
            state[name] = max(0.0, min(1.0, float(number)))
        except (TypeError, ValueError):
            continue
    return state


def _as_synth(value: Any) -> dict[str, float]:
    if not isinstance(value, dict):
        return {}
    state: dict[str, float] = {}
    for name, (low, high, _default) in SYNTH_PARAMS.items():
        number = value.get(name)
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            continue
        try:
            state[name] = max(low, min(high, float(number)))
        except (TypeError, ValueError):
            continue
    return state


def _as_order(value: Any) -> list[str]:
    chosen: list[str] = []
    if isinstance(value, (list, tuple)):
        for name in value:
            if isinstance(name, str) and name in EFFECTS and name not in chosen:
                chosen.append(name)
    for name in EFFECTS:
        if name not in chosen:
            chosen.append(name)
    return chosen


def _as_cutoff(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return DEFAULT_CUTOFF
    if number != number:
        return DEFAULT_CUTOFF
    return max(120.0, min(12000.0, number))


def _as_url(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        return ""
    try:
        return normalise_service_url(value)
    except ValueError:
        return ""


class Settings:
    def __init__(self, path: Path, values: dict[str, Any] | None = None):
        self.path = Path(path)
        self.values = self._clean(values or DEFAULTS)

    @classmethod
    def load(cls, path: Path) -> Settings:
        path = Path(path)
        values: dict[str, Any] = {}
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                raw = None
            if isinstance(raw, dict):
                values = raw
            else:
                try:
                    path.replace(path.with_name(path.name + ".corrupt"))
                except OSError:
                    pass
        return cls(path, {**DEFAULTS, **values})

    def _clean(self, values: dict[str, Any]) -> dict[str, Any]:
        return {
            "version": SETTINGS_VERSION,
            "master_volume": _as_volume(values.get("master_volume"), 0.8),
            "engine_voice": _as_choice(values.get("engine_voice"), ENGINE_VOICES, "samples"),
            "soundfont": _as_text(values.get("soundfont")),
            "soundfont_preset": _as_index(values.get("soundfont_preset"), INSTRUMENTS),
            "synth": _as_synth(values.get("synth")),
            "effects": _as_effects(values.get("effects")),
            "effect_order": _as_order(values.get("effect_order")),
            "effect_filter": _as_choice(values.get("effect_filter"), FILTER_KINDS, "off"),
            "effect_cutoff": _as_cutoff(values.get("effect_cutoff")),
            "theme": _as_choice(values.get("theme"), THEMES, "mocha"),
            "boot_animation": _as_bool(values.get("boot_animation"), True),
            "reduce_motion": _as_bool(values.get("reduce_motion"), False),
            "keyboard_map": clean_map(values.get("keyboard_map")),
            "sort_field": _as_choice(values.get("sort_field"), SORT_FIELDS, "name"),
            "sharing_enabled": _as_bool(values.get("sharing_enabled"), False),
            "sharing_url": _as_url(values.get("sharing_url")),
            "sharing_token": _as_text(values.get("sharing_token")),
        }

    def get(self, key: str) -> Any:
        return self.values.get(key, DEFAULTS.get(key))

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULTS or key == "version":
            raise SettingsError(f"Unknown setting: {key}")
        merged = dict(self.values)
        merged[key] = value
        self.values = self._clean(merged)

    def update(self, **values: Any) -> None:
        for key, value in values.items():
            self.set(key, value)

    def reset(self) -> None:
        self.values = self._clean(DEFAULTS)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.values, indent=2, sort_keys=True) + "\n"
        temp = self.path.with_name(self.path.name + ".tmp")
        temp.write_text(payload, encoding="utf-8")
        os.replace(temp, self.path)
