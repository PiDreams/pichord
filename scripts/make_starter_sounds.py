from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.audio.chords import midi_of
from app.input.keymap import PAD_IDS

RATE = 44100
SECONDS = 1.1
PEAK = 0.72
TARGET = Path(__file__).resolve().parents[1] / "assets" / "sounds"


def filename_for(pad_id: str) -> str:
    return pad_id.replace("#", "s").lower() + ".wav"


def pluck(frequency: float) -> np.ndarray:
    frames = int(RATE * SECONDS)
    time = np.arange(frames, dtype=np.float64) / RATE
    tone = np.zeros(frames, dtype=np.float64)
    for harmonic in range(1, 10):
        partial = harmonic * frequency
        if partial >= RATE / 2:
            break
        weight = 1.0 / harmonic**1.45
        tone += weight * np.sin(2.0 * np.pi * partial * time) * np.exp(-time * (1.7 + harmonic * 0.85))
    body = 0.4 * np.sin(np.pi * frequency * time) * np.exp(-time * 2.4)
    attack = np.clip(time / 0.005, 0.0, 1.0)
    signal = (tone + body) * attack
    fade = int(RATE * 0.05)
    signal[-fade:] *= np.linspace(1.0, 0.0, fade)
    peak = float(np.max(np.abs(signal))) or 1.0
    return (signal * (PEAK / peak)).astype(np.float32)


def main() -> int:
    import soundfile

    TARGET.mkdir(parents=True, exist_ok=True)
    for pad_id in PAD_IDS:
        midi = midi_of(pad_id)
        if midi is None:
            raise SystemExit(f"Unknown pad {pad_id}")
        frequency = 440.0 * 2.0 ** ((midi - 69) / 12.0)
        path = TARGET / filename_for(pad_id)
        soundfile.write(path, pluck(frequency), RATE, subtype="PCM_16")
        print(f"{path.name} {frequency:.2f} Hz {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
