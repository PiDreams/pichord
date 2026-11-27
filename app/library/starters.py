from __future__ import annotations

from pathlib import Path

from app.config import ASSETS_DIR
from app.input.keymap import PAD_IDS, KeyMap
from app.library.library import Library
from app.library.validation import ValidationError

STARTER_FOLDER = "Starter sounds"
STARTER_DIR = ASSETS_DIR / "sounds"


def filename_for(pad_id: str) -> str:
    return pad_id.replace("#", "s").lower() + ".wav"


def sound_path(pad_id: str) -> Path:
    return STARTER_DIR / filename_for(pad_id)


def install(library: Library, keymap: KeyMap) -> int:
    assignments = keymap.load()
    installed = 0
    for pad_id in PAD_IDS:
        if assignments[pad_id].sample_id:
            continue
        path = sound_path(pad_id)
        if not path.exists():
            continue
        sample = library.find_by_fingerprint(library.fingerprint(path))
        if sample is None:
            try:
                sample = library.import_file(path, folder=STARTER_FOLDER, name=f"{pad_id} pluck")
            except ValidationError:
                continue
        try:
            keymap.assign(pad_id, sample.id)
        except ValidationError:
            continue
        installed += 1
    return installed


def available() -> bool:
    return all(sound_path(pad_id).exists() for pad_id in PAD_IDS)
