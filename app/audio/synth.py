from __future__ import annotations

import numpy as np

VOICES = (
    "Saw",
    "Square",
    "Triangle",
    "Sine",
    "Unison Saw",
    "Analog Pad",
    "Dream Pad",
    "Sub Bass",
    "FM Piano",
    "Tape Keys",
    "FM Bell",
    "Glass Pluck",
    "Strings",
)
SECONDS = 1.6
PEAK = 0.55


def frequency(midi: int) -> float:
    return 440.0 * 2.0 ** ((float(midi) - 69.0) / 12.0)


def _time(frames: int, rate: int) -> np.ndarray:
    return np.arange(frames, dtype=np.float64) / float(rate)


def _envelope(
    seconds: np.ndarray,
    attack: float,
    decay: float,
    release: float,
    duration: float,
) -> np.ndarray:
    rise = np.clip(seconds / max(attack, 1e-4), 0.0, 1.0)
    body = np.exp(-seconds * decay)
    tail = np.clip((duration - seconds) / max(release, 1e-4), 0.0, 1.0)
    return rise * body * tail


def _saw(phase: np.ndarray) -> np.ndarray:
    return 2.0 * (phase - np.floor(phase + 0.5))


def _lowpass(signal: np.ndarray, rate: int, cutoff: float, order: int = 2) -> np.ndarray:
    spectrum = np.fft.rfft(signal)
    freqs = np.fft.rfftfreq(signal.shape[0], 1.0 / rate)
    response = 1.0 / (1.0 + np.power(freqs / max(cutoff, 20.0), order))
    return np.fft.irfft(spectrum * response, n=signal.shape[0])


def _additive(base: float, seconds: np.ndarray, rate: int, partials: int) -> np.ndarray:
    tone = np.zeros_like(seconds)
    for index in range(1, partials + 1):
        partial = base * index
        if partial >= rate / 2.0:
            break
        tone += np.sin(2.0 * np.pi * partial * seconds) / (index**1.35)
    return tone


def render(voice: str, midi: int, rate: int) -> np.ndarray:
    frames = int(rate * SECONDS)
    seconds = _time(frames, rate)
    base = frequency(midi)
    phase = base * seconds
    if voice == "Sine":
        signal = np.sin(2.0 * np.pi * phase) + 0.22 * np.sin(4.0 * np.pi * phase)
        env = _envelope(seconds, 0.01, 1.4, 0.12, SECONDS)
    elif voice == "FM Piano":
        modulator = np.sin(2.0 * np.pi * base * 2.0 * seconds) * 3.2 * np.exp(-seconds * 3.6)
        signal = np.sin(2.0 * np.pi * phase + modulator)
        env = _envelope(seconds, 0.004, 2.6, 0.10, SECONDS)
    elif voice == "FM Bell":
        modulator = np.sin(2.0 * np.pi * base * 3.5 * seconds) * 5.0 * np.exp(-seconds * 2.0)
        signal = np.sin(2.0 * np.pi * phase + modulator) + 0.4 * np.sin(2.0 * np.pi * base * 2.01 * seconds)
        env = _envelope(seconds, 0.002, 1.5, 0.35, SECONDS)
    elif voice == "Square":
        signal = _lowpass(_additive(base, seconds, rate, 21), rate, 4200.0)
        env = _envelope(seconds, 0.008, 1.2, 0.12, SECONDS)
    elif voice == "Triangle":
        tone = np.zeros_like(seconds)
        for index in range(1, 22, 2):
            tone += ((-1) ** ((index - 1) // 2)) * np.sin(2.0 * np.pi * base * index * seconds) / (index**2)
        signal = _lowpass(tone, rate, 6000.0)
        env = _envelope(seconds, 0.006, 1.3, 0.18, SECONDS)
    elif voice == "Unison Saw":
        signal = np.zeros_like(seconds)
        for cents in (-9.0, -3.0, 3.0, 9.0):
            signal += _saw(phase * 2.0 ** (cents / 1200.0))
        signal = _lowpass(signal, rate, 3600.0)
        env = _envelope(seconds, 0.35, 0.5, 0.4, SECONDS)
    elif voice == "Dream Pad":
        tone = 0.6 * _additive(base, seconds, rate, 7) + 0.5 * _saw(phase * 1.0025) + 0.3 * _saw(phase * 0.9975)
        signal = _lowpass(tone, rate, 2400.0)
        env = _envelope(seconds, 0.55, 0.3, 0.55, SECONDS)
    elif voice == "Sub Bass":
        signal = np.sin(2.0 * np.pi * phase) + 0.35 * _lowpass(_additive(base, seconds, rate, 9), rate, 900.0)
        env = _envelope(seconds, 0.004, 1.8, 0.2, SECONDS)
    elif voice == "Analog Pad":
        signal = 0.7 * _saw(phase) + 0.5 * _saw(phase * 1.0042) + 0.4 * _additive(base, seconds, rate, 5)
        env = _envelope(seconds, 0.45, 0.22, 0.5, SECONDS)
    elif voice == "Tape Keys":
        drift = 1.0 + 0.0015 * np.sin(2.0 * np.pi * 5.2 * seconds)
        tine = 0.35 * np.sin(2.0 * np.pi * base * 3.0 * seconds) * np.exp(-seconds * 6.0)
        body = 0.3 * np.sin(2.0 * np.pi * base * 2.0 * seconds) * np.exp(-seconds * 2.2)
        signal = _additive(base, seconds, rate, 8) * drift + tine + body
        env = _envelope(seconds, 0.006, 1.5, 0.24, SECONDS)
    elif voice == "Glass Pluck":
        modulator = np.sin(2.0 * np.pi * base * 7.0 * seconds) * 2.2 * np.exp(-seconds * 9.0)
        signal = np.sin(2.0 * np.pi * phase + modulator) + 0.5 * np.sin(2.0 * np.pi * base * 2.004 * seconds)
        env = _envelope(seconds, 0.002, 5.0, 0.06, SECONDS)
    elif voice == "Strings":
        signal = (
            _saw(phase)
            + _saw(phase * 1.0031)
            + _saw(phase * 0.9969)
            + 0.15 * _additive(base, seconds, rate, 6)
        )
        env = _envelope(seconds, 0.16, 0.35, 0.30, SECONDS)
    elif voice == "Saw":
        signal = _additive(base, seconds, rate, 18) + 0.6 * _saw(phase)
        env = _envelope(seconds, 0.01, 1.1, 0.15, SECONDS)
    else:
        signal = _additive(base, seconds, rate, 12)
        env = _envelope(seconds, 0.01, 1.4, 0.12, SECONDS)
    shaped = np.tanh(signal * env * 0.8)
    peak = float(np.max(np.abs(shaped))) or 1.0
    mono = (shaped * (PEAK / peak)).astype(np.float32)
    return np.stack((mono, mono), axis=1)
