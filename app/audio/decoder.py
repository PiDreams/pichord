from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.library.validation import ValidationError


class AudioDecodeError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass(frozen=True)
class DecodedAudio:
    data: np.ndarray
    sample_rate: int
    duration: float


def _read_with_soundfile(path: Path) -> tuple[np.ndarray, int]:
    try:
        import soundfile
    except ImportError as exc:
        raise AudioDecodeError("The soundfile package is not installed.") from exc
    try:
        data, rate = soundfile.read(str(path), dtype="float32", always_2d=True)
    except Exception as exc:
        raise AudioDecodeError("That audio file could not be decoded.") from exc
    if data.size == 0:
        raise AudioDecodeError("That audio file contains no audio.")
    return np.ascontiguousarray(data, dtype=np.float32), int(rate)


def _read_with_ffmpeg(path: Path) -> tuple[np.ndarray, int]:
    binary = shutil.which("ffmpeg")
    if not binary:
        raise AudioDecodeError("MP3 playback on this device needs FFmpeg installed.")
    with tempfile.TemporaryDirectory(dir=path.parent if path.parent.exists() else None) as temp:
        target = Path(temp) / "decoded.wav"
        command = [
            binary,
            "-v",
            "error",
            "-y",
            "-i",
            str(path),
            "-acodec",
            "pcm_s16le",
            str(target),
        ]
        try:
            result = subprocess.run(command, capture_output=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            raise AudioDecodeError("That audio file could not be decoded.") from exc
        if result.returncode != 0 or not target.exists():
            raise AudioDecodeError("That audio file could not be decoded.")
        return _read_with_soundfile(target)


def _to_stereo(data: np.ndarray) -> np.ndarray:
    if data.shape[1] == 2:
        return data
    if data.shape[1] == 1:
        return np.repeat(data, 2, axis=1)
    return data[:, :2]


def decode_audio(path: Path) -> DecodedAudio:
    target = Path(path)
    try:
        data, rate = _read_with_soundfile(target)
    except AudioDecodeError:
        if target.suffix.lower() != ".mp3":
            raise
        data, rate = _read_with_ffmpeg(target)
    if rate <= 0:
        raise AudioDecodeError("That audio file has an unsupported sample rate.")
    stereo = _to_stereo(data)
    return DecodedAudio(
        data=stereo,
        sample_rate=int(rate),
        duration=float(stereo.shape[0]) / float(rate),
    )


def validate_audio_file(path: Path) -> None:
    try:
        decode_audio(path)
    except AudioDecodeError as exc:
        raise ValidationError(exc.message, "unreadable") from exc
