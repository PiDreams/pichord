from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.audio.decoder import AudioDecodeError, decode_audio
from app.config import AUDIO_BLOCK_SIZE, DEFAULT_SAMPLE_RATE

CACHE_LIMIT = 48


class AudioError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class Voice:
    key: str
    data: np.ndarray
    position: int
    volume: float


def resample(data: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or data.shape[0] == 0:
        return data
    frames = data.shape[0]
    target_frames = max(1, int(round(frames * float(target_rate) / float(source_rate))))
    source_index = np.linspace(0.0, float(frames - 1), num=target_frames)
    grid = np.arange(frames, dtype=np.float64)
    result = np.empty((target_frames, data.shape[1]), dtype=np.float32)
    for channel in range(data.shape[1]):
        result[:, channel] = np.interp(source_index, grid, data[:, channel]).astype(np.float32)
    return result


class AudioEngine:
    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        block_size: int = AUDIO_BLOCK_SIZE,
        master_volume: float = 0.8,
    ):
        self.sample_rate = int(sample_rate)
        self.block_size = int(block_size)
        self._master = max(0.0, min(1.0, float(master_volume)))
        self._lock = threading.RLock()
        self._voices: dict[str, Voice] = {}
        self._cache: dict[str, np.ndarray] = {}
        self._stream = None
        self._backend = None
        self.available = False
        self.last_error = ""
        self.device_name = ""

    @property
    def master_volume(self) -> float:
        return self._master

    @property
    def active_keys(self) -> set[str]:
        with self._lock:
            return set(self._voices)

    @property
    def voice_count(self) -> int:
        with self._lock:
            return len(self._voices)

    def set_master_volume(self, value: float) -> None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return
        self._master = max(0.0, min(1.0, number))

    def start(self) -> bool:
        if self._stream is not None:
            return True
        try:
            import sounddevice
        except Exception as exc:
            self.available = False
            self.last_error = f"Audio backend could not be loaded: {exc}"
            return False
        last_error = ""
        for rate in dict.fromkeys((self.sample_rate, 48000, 44100)):
            try:
                device = sounddevice.query_devices(kind="output")
                stream = sounddevice.OutputStream(
                    samplerate=rate,
                    channels=2,
                    blocksize=self.block_size,
                    dtype="float32",
                    callback=self._callback,
                )
                stream.start()
            except Exception as exc:
                last_error = str(exc)
                continue
            self.sample_rate = int(rate)
            self._stream = stream
            self._backend = sounddevice
            self.device_name = str(device.get("name", "default"))
            self.available = True
            self.last_error = ""
            return True
        self.available = False
        self.last_error = last_error or "No working audio output device was found."
        return False

    def close(self) -> None:
        stream = self._stream
        self._stream = None
        self.available = False
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        self.stop_all()

    def load(self, path: Path) -> np.ndarray:
        target = Path(path)
        try:
            stamp = target.stat().st_mtime
        except OSError as exc:
            raise AudioError("That sample file is not available.") from exc
        cache_key = f"{target}|{stamp}|{self.sample_rate}"
        with self._lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            return cached
        try:
            decoded = decode_audio(target)
        except AudioDecodeError as exc:
            raise AudioError(exc.message) from exc
        data = resample(decoded.data, decoded.sample_rate, self.sample_rate)
        with self._lock:
            if len(self._cache) >= CACHE_LIMIT:
                self._cache.pop(next(iter(self._cache)))
            self._cache[cache_key] = data
        return data

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()

    def trigger(self, key: str, path: Path, volume: float = 1.0) -> None:
        if not self.available:
            raise AudioError(self.last_error or "Audio output is not available.")
        data = self.load(path)
        self.start_voice(key, data, volume)

    def start_voice(self, key: str, data: np.ndarray, volume: float = 1.0) -> None:
        voice = Voice(
            key=str(key),
            data=np.array(data, dtype=np.float32, copy=True),
            position=0,
            volume=max(0.0, min(1.0, float(volume))),
        )
        with self._lock:
            self._voices[str(key)] = voice

    def stop(self, key: str) -> None:
        with self._lock:
            self._voices.pop(str(key), None)

    def stop_all(self) -> None:
        with self._lock:
            self._voices.clear()

    def _render(self, frames: int) -> np.ndarray:
        output = np.zeros((frames, 2), dtype=np.float32)
        with self._lock:
            voices = list(self._voices.values())
            master = self._master
            if not voices:
                return output
            finished: list[str] = []
            for voice in voices:
                remaining = voice.data.shape[0] - voice.position
                if remaining <= 0:
                    finished.append(voice.key)
                    continue
                count = min(frames, remaining)
                segment = voice.data[voice.position : voice.position + count]
                output[:count] += segment * (voice.volume * master)
                voice.position += count
                if voice.position >= voice.data.shape[0]:
                    finished.append(voice.key)
            for key in finished:
                self._voices.pop(key, None)
        np.clip(output, -1.0, 1.0, out=output)
        return output

    def _callback(self, outdata, frames, time_info, status) -> None:
        outdata[:] = self._render(frames)
