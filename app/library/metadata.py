from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path

from app.library.validation import ValidationError


@dataclass(frozen=True)
class AudioInfo:
    duration: float
    sample_rate: int
    channels: int
    frames: int


def _from_soundfile(path: Path) -> AudioInfo | None:
    try:
        import soundfile
    except ImportError:
        return None
    try:
        info = soundfile.info(str(path))
    except Exception:
        return None
    if info.samplerate <= 0 or info.frames <= 0:
        return None
    return AudioInfo(
        duration=float(info.frames) / float(info.samplerate),
        sample_rate=int(info.samplerate),
        channels=int(info.channels),
        frames=int(info.frames),
    )


def _from_wave(path: Path) -> AudioInfo | None:
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            channels = handle.getnchannels()
    except (wave.Error, EOFError, OSError):
        return None
    if rate <= 0 or frames <= 0:
        return None
    return AudioInfo(duration=float(frames) / float(rate), sample_rate=int(rate), channels=int(channels), frames=int(frames))


def read_audio_info(path: Path) -> AudioInfo:
    target = Path(path)
    info = _from_soundfile(target)
    if info is None and target.suffix.lower() == ".wav":
        info = _from_wave(target)
    if info is None:
        raise ValidationError("That audio file could not be read.", "unreadable")
    return info
