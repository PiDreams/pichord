from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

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
FILTER_KINDS = ("lowpass", "highpass")
PARAMS: dict[str, tuple[float, float, float]] = {
    "attack": (0.0, 2.0, 0.01),
    "decay": (0.01, 4.0, 1.1),
    "sustain": (0.0, 1.0, 0.3),
    "release": (0.02, 2.0, 0.18),
    "cutoff": (80.0, 12000.0, 4200.0),
    "resonance": (0.5, 8.0, 0.8),
    "unison": (1.0, 4.0, 1.0),
    "detune": (0.0, 40.0, 0.0),
    "fm_ratio": (0.25, 12.0, 2.0),
    "fm_index": (0.0, 12.0, 3.0),
}
DEFAULT_PARAMS = {name: spec[2] for name, spec in PARAMS.items()}

SETUPS: dict[str, dict[str, object]] = {
    "Saw": {"wave": "saw", "engine": "analog"},
    "Square": {"wave": "square", "engine": "analog", "cutoff": 4200.0},
    "Triangle": {"wave": "triangle", "engine": "analog", "cutoff": 6000.0},
    "Sine": {"wave": "sine", "engine": "analog", "decay": 1.4, "release": 0.12},
    "Unison Saw": {
        "wave": "saw",
        "engine": "analog",
        "unison": 4,
        "detune": 9.0,
        "attack": 0.3,
        "sustain": 0.6,
        "release": 0.35,
        "cutoff": 3600.0,
    },
    "Analog Pad": {
        "wave": "saw",
        "engine": "analog",
        "attack": 0.45,
        "sustain": 0.75,
        "release": 0.5,
        "cutoff": 2600.0,
    },
    "Dream Pad": {
        "wave": "triangle",
        "engine": "analog",
        "unison": 2,
        "detune": 4.0,
        "attack": 0.55,
        "sustain": 0.8,
        "release": 0.55,
        "cutoff": 2400.0,
    },
    "Sub Bass": {
        "wave": "sine",
        "engine": "analog",
        "decay": 1.8,
        "sustain": 0.25,
        "cutoff": 900.0,
    },
    "FM Piano": {
        "engine": "fm",
        "fm_ratio": 2.0,
        "fm_index": 3.4,
        "decay": 2.6,
        "sustain": 0.0,
        "release": 0.1,
        "cutoff": 8000.0,
    },
    "Tape Keys": {
        "engine": "fm",
        "fm_ratio": 3.0,
        "fm_index": 1.1,
        "decay": 1.5,
        "sustain": 0.15,
        "release": 0.24,
        "cutoff": 6000.0,
    },
    "FM Bell": {
        "engine": "fm",
        "fm_ratio": 3.5,
        "fm_index": 5.0,
        "decay": 1.5,
        "sustain": 0.05,
        "release": 0.35,
        "cutoff": 9000.0,
    },
    "Glass Pluck": {
        "engine": "fm",
        "fm_ratio": 7.0,
        "fm_index": 2.4,
        "decay": 5.0,
        "sustain": 0.0,
        "release": 0.06,
        "cutoff": 10000.0,
    },
    "Strings": {
        "wave": "saw",
        "engine": "analog",
        "unison": 3,
        "detune": 3.5,
        "attack": 0.16,
        "sustain": 0.85,
        "release": 0.3,
        "cutoff": 5000.0,
    },
}


def frequency(midi: int) -> float:
    return 440.0 * 2.0 ** ((float(midi) - 69.0) / 12.0)


def clean_params(params: dict | None = None, voice: str = "") -> dict[str, float]:
    values = dict(DEFAULT_PARAMS)
    setup = SETUPS.get(voice, {})
    for name in PARAMS:
        if name in setup:
            values[name] = float(setup[name])
    for name, value in dict(params or {}).items():
        if name not in PARAMS:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        low, high, _default = PARAMS[name]
        values[name] = max(low, min(high, number))
    return values


def _time(frames: int, rate: int) -> np.ndarray:
    return np.arange(frames, dtype=np.float64) / float(rate)


def _adsr(
    seconds: np.ndarray,
    attack: float,
    decay: float,
    sustain: float,
    release: float,
    duration: float,
) -> np.ndarray:
    rise = max(attack, 1e-4)
    fall = max(decay, 1e-4)
    tail = max(release, 1e-4)
    hold = max(duration - tail, rise)
    level = np.where(
        seconds < rise,
        seconds / rise,
        1.0 - (1.0 - sustain) * np.clip((seconds - rise) / fall, 0.0, 1.0),
    )
    fade = np.clip((duration - seconds) / tail, 0.0, 1.0)
    return np.where(seconds >= hold, level * fade, level)


def _saw(phase: np.ndarray) -> np.ndarray:
    return 2.0 * (phase - np.floor(phase + 0.5))


def _additive(base: float, seconds: np.ndarray, rate: int, partials: int, odd_only: bool = False) -> np.ndarray:
    tone = np.zeros_like(seconds)
    for index in range(1, partials + 1):
        if odd_only and index % 2 == 0:
            continue
        partial = base * index
        if partial >= rate / 2.0:
            break
        tone += np.sin(2.0 * np.pi * partial * seconds) / (index**1.35)
    return tone


def _wave(wave: str, base: float, seconds: np.ndarray, rate: int) -> np.ndarray:
    if wave == "sine":
        return np.sin(2.0 * np.pi * base * seconds)
    if wave == "saw":
        return _saw(base * seconds) * 0.7 + _additive(base, seconds, rate, 12) * 0.3
    if wave == "square":
        return _additive(base, seconds, rate, 21, odd_only=True)
    return _additive(base, seconds, rate, 21, odd_only=True) * 0.7 + np.sin(2.0 * np.pi * base * seconds) * 0.3


def _biquad(kind: str, cutoff: float, rate: int, q: float) -> tuple[np.ndarray, np.ndarray]:
    w0 = 2.0 * np.pi * min(cutoff, rate * 0.45) / rate
    alpha = np.sin(w0) / (2.0 * max(q, 0.5))
    cosw = np.cos(w0)
    if kind == "highpass":
        b = np.array([(1.0 + cosw) / 2.0, -(1.0 + cosw), (1.0 + cosw) / 2.0])
    else:
        b = np.array([(1.0 - cosw) / 2.0, 1.0 - cosw, (1.0 - cosw) / 2.0])
    a = np.array([1.0 + alpha, -2.0 * cosw, 1.0 - alpha])
    return b / a[0], a / a[0]


def render(voice: str, midi: int, rate: int, params: dict | None = None) -> np.ndarray:
    values = clean_params(params, voice)
    setup = SETUPS.get(voice, {})
    engine = str(setup.get("engine", "analog"))
    frames = int(rate * SECONDS)
    seconds = _time(frames, rate)
    base = frequency(midi)
    envelope = _adsr(
        seconds,
        values["attack"],
        values["decay"],
        values["sustain"],
        values["release"],
        SECONDS,
    )
    if engine == "fm":
        modulator = np.sin(2.0 * np.pi * base * values["fm_ratio"] * seconds)
        depth = values["fm_index"] * np.exp(-seconds * 1.8)
        signal = np.sin(2.0 * np.pi * base * seconds + depth * modulator)
    else:
        count = int(round(values["unison"]))
        offsets = (
            np.linspace(-values["detune"], values["detune"], count)
            if count > 1 and values["detune"] > 0.0
            else np.zeros(max(1, count))
        )
        signal = np.zeros_like(seconds)
        for cents in offsets:
            detuned = base * 2.0 ** (float(cents) / 1200.0)
            signal += _wave(str(setup.get("wave", "saw")), detuned, seconds, rate)
        signal /= max(1, len(offsets))
    shaped = np.tanh(signal * envelope * 0.9)
    b, a = _biquad("lowpass", values["cutoff"], rate, values["resonance"])
    filtered = lfilter(b, a, shaped)
    peak = float(np.max(np.abs(filtered))) or 1.0
    mono = (filtered * (PEAK / peak)).astype(np.float32)
    return np.stack((mono, mono), axis=1)
