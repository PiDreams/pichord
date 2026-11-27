from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

EFFECTS = ("drive", "filter", "chorus", "tremolo", "delay", "reverb")
DEFAULT_ORDER = EFFECTS
FILTER_KINDS = ("off", "lowpass", "highpass")
DEFAULT_STATE = {name: 0.0 for name in EFFECTS}
DEFAULT_CUTOFF = 2400.0
MIN_CUTOFF = 120.0
MAX_CUTOFF = 12000.0


def _biquad(kind: str, cutoff: float, rate: int, q: float = 0.707) -> tuple[np.ndarray, np.ndarray]:
    w0 = 2.0 * np.pi * min(cutoff, rate * 0.45) / rate
    alpha = np.sin(w0) / (2.0 * q)
    cosw = np.cos(w0)
    if kind == "highpass":
        b = np.array([(1.0 + cosw) / 2.0, -(1.0 + cosw), (1.0 + cosw) / 2.0])
    else:
        b = np.array([(1.0 - cosw) / 2.0, 1.0 - cosw, (1.0 - cosw) / 2.0])
    a = np.array([1.0 + alpha, -2.0 * cosw, 1.0 - alpha])
    return b / a[0], a / a[0]


class Drive:
    def process(self, block: np.ndarray, amount: float) -> np.ndarray:
        gain = 1.0 + amount * 14.0
        shaped = np.tanh(block * gain) / np.tanh(gain)
        return (block * (1.0 - amount) + shaped * amount).astype(np.float32)


class Filter:
    def __init__(self, rate: int):
        self.rate = int(rate)
        self.key: tuple[str, int] | None = None
        self.b = np.array([1.0])
        self.a = np.array([1.0])
        self.state: np.ndarray | None = None

    def process(self, block: np.ndarray, amount: float, kind: str, cutoff: float) -> np.ndarray:
        key = (kind, int(round(cutoff)))
        if key != self.key:
            self.key = key
            self.b, self.a = _biquad(kind, cutoff, self.rate)
            self.state = np.zeros((max(len(self.a), len(self.b)) - 1, block.shape[1]), dtype=np.float64)
        filtered, self.state = lfilter(self.b, self.a, block, axis=0, zi=self.state)
        return (block * (1.0 - amount) + filtered * amount).astype(np.float32)


class Chorus:
    def __init__(self, rate: int):
        self.rate = int(rate)
        self.size = max(1, int(0.04 * self.rate))
        self.history = np.zeros((self.size, 2), dtype=np.float32)
        self.frame = 0

    def process(self, block: np.ndarray, amount: float) -> np.ndarray:
        frames = block.shape[0]
        combined = np.concatenate((self.history, block)).astype(np.float32)
        total = combined.shape[0]
        times = (np.arange(frames) + self.frame) / self.rate
        depth = 0.003 + 0.004 * amount
        delays = (0.012 + depth * np.sin(2.0 * np.pi * 0.55 * times)) * self.rate
        source = (total - frames) + np.arange(frames) - delays
        source = np.clip(source, 0.0, total - 2.0)
        low = np.floor(source).astype(np.int64)
        frac = (source - low)[:, None].astype(np.float32)
        wet = combined[low] * (1.0 - frac) + combined[low + 1] * frac
        self.history = combined[-self.size :]
        self.frame += frames
        return (block * (1.0 - amount * 0.7) + wet * amount * 0.7).astype(np.float32)


class Tremolo:
    def __init__(self, rate: int):
        self.rate = int(rate)
        self.frame = 0

    def process(self, block: np.ndarray, amount: float) -> np.ndarray:
        times = (np.arange(block.shape[0]) + self.frame) / self.rate
        lfo = 0.5 + 0.5 * np.sin(2.0 * np.pi * 5.0 * times)
        gain = (1.0 - amount) + amount * lfo
        self.frame += block.shape[0]
        return (block * gain[:, None]).astype(np.float32)


class Echo:
    def __init__(self, rate: int):
        self.rate = int(rate)
        self.size = max(1, int(0.28 * self.rate))
        self.history = np.zeros((self.size, 2), dtype=np.float32)

    def process(self, block: np.ndarray, amount: float) -> np.ndarray:
        frames = block.shape[0]
        delayed = self.history[:frames].copy()
        written = block + delayed * 0.38
        self.history = np.concatenate((self.history[frames:], written.astype(np.float32)))
        return (block * (1.0 - amount * 0.4) + delayed * amount * 0.7).astype(np.float32)


class Reverb:
    def __init__(self, rate: int):
        scale = rate / 44100.0
        self.delays = [max(2, int(d * scale)) for d in (1116, 1188, 1277, 1356)]
        self.state = [np.zeros((size, 2), dtype=np.float32) for size in self.delays]
        self.spread = max(2, int(556 * scale))
        self.tail = np.zeros((self.spread, 2), dtype=np.float32)

    def process(self, block: np.ndarray, amount: float) -> np.ndarray:
        limit = min(self.spread, min(self.delays))
        if block.shape[0] <= limit:
            return self._block(block, amount)
        parts = [
            self._block(block[start : start + limit], amount)
            for start in range(0, block.shape[0], limit)
        ]
        return np.concatenate(parts)

    def _block(self, block: np.ndarray, amount: float) -> np.ndarray:
        frames = block.shape[0]
        wet = np.zeros_like(block)
        for index, _size in enumerate(self.delays):
            history = self.state[index]
            delayed = history[:frames]
            feedback = block + delayed * 0.79
            self.state[index] = np.concatenate((history[frames:], feedback.astype(np.float32)))
            wet += delayed
        wet /= float(len(self.delays))
        head = self.tail[:frames]
        self.tail = np.concatenate((self.tail[frames:], (wet + head * 0.5).astype(np.float32)))
        wet = wet * 0.7 + head * 0.3
        mix = min(1.0, amount) * 0.75
        return (block * (1.0 - mix) + wet * mix).astype(np.float32)


class Chain:
    def __init__(self, rate: int):
        self.rate = int(rate)
        self.drive = Drive()
        self.filter = Filter(rate)
        self.chorus = Chorus(rate)
        self.tremolo = Tremolo(rate)
        self.echo = Echo(rate)
        self.reverb = Reverb(rate)
        self.state: dict[str, float] = dict(DEFAULT_STATE)
        self.order: tuple[str, ...] = DEFAULT_ORDER
        self.kind = "off"
        self.cutoff = DEFAULT_CUTOFF

    def configure(
        self,
        state: dict | None = None,
        order: list | tuple | None = None,
        kind: str = "off",
        cutoff: float = DEFAULT_CUTOFF,
    ) -> None:
        values = dict(DEFAULT_STATE)
        for name, amount in dict(state or {}).items():
            if name in values:
                try:
                    values[name] = max(0.0, min(1.0, float(amount)))
                except (TypeError, ValueError):
                    continue
        self.state = values
        chosen = [name for name in list(order or DEFAULT_ORDER) if name in EFFECTS]
        for name in DEFAULT_ORDER:
            if name not in chosen:
                chosen.append(name)
        self.order = tuple(chosen)
        self.kind = kind if kind in FILTER_KINDS else "off"
        self.cutoff = max(MIN_CUTOFF, min(MAX_CUTOFF, float(cutoff)))

    @property
    def busy(self) -> bool:
        if self.kind != "off" and self.state.get("filter", 0.0) > 0.0:
            return True
        return any(amount > 0.0 for name, amount in self.state.items())

    def reset(self) -> None:
        rate = self.rate
        self.drive = Drive()
        self.filter = Filter(rate)
        self.chorus = Chorus(rate)
        self.tremolo = Tremolo(rate)
        self.echo = Echo(rate)
        self.reverb = Reverb(rate)

    def process(self, block: np.ndarray) -> np.ndarray:
        if not self.busy:
            return block
        out = block
        for name in self.order:
            amount = self.state.get(name, 0.0)
            if name == "filter":
                if self.kind != "off" and amount > 0.0:
                    out = self.filter.process(out, amount, self.kind, self.cutoff)
                continue
            if amount <= 0.0:
                continue
            if name == "drive":
                out = self.drive.process(out, amount)
            elif name == "chorus":
                out = self.chorus.process(out, amount)
            elif name == "tremolo":
                out = self.tremolo.process(out, amount)
            elif name == "delay":
                out = self.echo.process(out, amount)
            elif name == "reverb":
                out = self.reverb.process(out, amount)
        return out
