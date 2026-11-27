from __future__ import annotations

import os
import threading
from pathlib import Path

import numpy as np

from app.config import ASSETS_DIR, Paths

INSTRUMENTS = (
    ("Saw lead", 81),
    ("Square lead", 80),
    ("Fifths lead", 86),
    ("Chiff lead", 83),
    ("Warm pad", 89),
    ("Polysynth pad", 90),
    ("Metallic pad", 93),
    ("Halo pad", 94),
    ("Sweep pad", 95),
    ("Crystal", 98),
    ("Atmosphere", 99),
    ("Sci-fi", 103),
    ("Synth bass", 38),
    ("Rubber bass", 39),
)
SECONDS = 2.2
RELEASE_AT = 0.55
TARGET_RMS = 0.12
PEAK_LIMIT = 0.9
CHUNK = 4096
SYSTEM_PATHS = (
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/default-GM.sf2",
    "/usr/share/soundfonts/FluidR3_GM.sf2",
    "/usr/share/soundfonts/default.sf2",
)
VFOLDER = ASSETS_DIR / "soundfonts"
VENDOR = ASSETS_DIR.parent / "vendor" / "fluidsynth"
_HANDLES: list[object] = []
_CACHE: dict[tuple[int, str], tuple[object, int]] = {}
_LOCK = threading.RLock()


def search_folders() -> tuple[Path, ...]:
    return (VFOLDER, Paths.default().root / "soundfonts")


def _prepare() -> None:
    if not VENDOR.is_dir():
        return
    text = str(VENDOR)
    parts = os.environ.get("PATH", "").split(os.pathsep)
    if text not in parts:
        os.environ["PATH"] = text + os.pathsep + os.environ.get("PATH", "")
    add = getattr(os, "add_dll_directory", None)
    if add is None:
        return
    try:
        _HANDLES.append(add(text))
    except OSError:
        pass


def module():
    _prepare()
    try:
        import fluidsynth
    except Exception:
        return None
    return fluidsynth


def soundfont_path(custom: str = "") -> Path | None:
    text = str(custom or "").strip()
    if text:
        path = Path(text).expanduser()
        return path if path.is_file() else None
    for folder in search_folders():
        if folder.is_dir():
            for found in sorted(folder.glob("*.sf2")):
                if found.is_file():
                    return found
    for name in SYSTEM_PATHS:
        path = Path(name)
        if path.is_file():
            return path
    return None


def status(custom: str = "") -> tuple[bool, str]:
    if module() is None:
        return False, "SoundFonts need pyfluidsynth and the FluidSynth library."
    path = soundfont_path(custom)
    if path is None:
        return False, "No .sf2 file found. Put one in assets/soundfonts or set its path in Settings."
    return True, f"FluidSynth ready · {path.name}"


def program_for(index: int) -> int:
    if 0 <= int(index) < len(INSTRUMENTS):
        return INSTRUMENTS[int(index)][1]
    return INSTRUMENTS[0][1]


def _shape(raw) -> np.ndarray:
    data = np.asarray(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if data.size % 2:
        data = data[:-1]
    frames = data.reshape(-1, 2)
    if not frames.size:
        return frames
    peak = float(np.max(np.abs(frames)))
    rms = float(np.sqrt(np.mean(np.square(frames))))
    if peak <= 0.0 or rms <= 0.0:
        return frames
    gain = TARGET_RMS / rms
    return frames * min(gain, PEAK_LIMIT / peak)


def _session(rate: int, path: Path) -> tuple[object, int] | None:
    key = (int(rate), str(path))
    with _LOCK:
        session = _CACHE.get(key)
        if session is not None:
            return session
        library = module()
        if library is None:
            return None
        try:
            synth = library.Synth(samplerate=float(rate))
            sfid = int(synth.sfload(str(path)))
        except Exception:
            return None
        if sfid < 0:
            return None
        session = (synth, sfid)
        _CACHE[key] = session
        return session


def forget() -> None:
    with _LOCK:
        for synth, _sfid in _CACHE.values():
            try:
                synth.delete()
            except Exception:
                pass
        _CACHE.clear()


def render(
    instrument: int,
    midi: int,
    rate: int,
    custom: str = "",
    seconds: float = SECONDS,
) -> np.ndarray | None:
    path = soundfont_path(custom)
    if path is None:
        return None
    session = _session(int(rate), path)
    if session is None:
        return None
    synth, sfid = session
    frames = max(1, int(rate * seconds))
    release = max(1, int(frames * RELEASE_AT))
    collected: list[np.ndarray] = []
    released = False
    with _LOCK:
        try:
            synth.system_reset()
            synth.program_select(0, sfid, 0, program_for(instrument))
            synth.noteon(0, int(midi), 100)
            done = 0
            while done < frames:
                count = min(CHUNK, frames - done)
                collected.append(np.asarray(synth.get_samples(count), dtype=np.int16))
                done += count
                if not released and done >= release:
                    synth.noteoff(0, int(midi))
                    released = True
        except Exception:
            forget()
            return None
    if not released or not collected:
        return None
    return _shape(np.concatenate(collected))
