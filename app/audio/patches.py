from __future__ import annotations

from app.audio import soundfont
from app.audio.synth import VOICES

Patch = tuple[str, int, str]


def all_patches() -> list[Patch]:
    items: list[Patch] = [(voice, 0, voice) for voice in VOICES]
    items.extend(
        ("SoundFont", index, name) for index, (name, _program) in enumerate(soundfont.INSTRUMENTS)
    )
    return items


def find_patch(voice: str, preset: int) -> int:
    keys = [(item_voice, item_preset) for item_voice, item_preset, _name in all_patches()]
    try:
        return keys.index((voice, int(preset)))
    except ValueError:
        return 0


def step_patch(voice: str, preset: int, step: int) -> Patch:
    items = all_patches()
    if not items:
        return ("samples", 0, "Samples")
    index = (find_patch(voice, preset) + int(step)) % len(items)
    return items[index]
