from __future__ import annotations

import numpy as np
import pytest

from app.audio.effects import Chain
from app.audio.engine import AudioEngine
from app.storage.settings import Settings

RATE = 44100
FRAMES = 512


def tone(freq: float = 440.0, frames: int = FRAMES, amplitude: float = 0.4) -> np.ndarray:
    times = np.arange(frames) / RATE
    wave = amplitude * np.sin(2.0 * np.pi * freq * times)
    return np.stack((wave, wave), axis=1).astype(np.float32)


def chain_with(**amounts: float) -> Chain:
    chain = Chain(RATE)
    chain.configure(amounts)
    return chain


def rms(block: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(block))))


def test_everything_off_passes_the_signal_through() -> None:
    block = tone()
    chain = Chain(RATE)
    assert chain.busy is False
    assert np.allclose(chain.process(block), block)


def test_drive_adds_level_and_harmonics() -> None:
    block = tone()
    chain = chain_with(drive=0.9)
    out = chain.process(block)
    assert chain.busy is True
    assert rms(out) > rms(block) * 1.4
    spectrum = np.abs(np.fft.rfft(out[:, 0]))
    fundamental = spectrum[int(440 / (RATE / FRAMES))]
    harmonics = spectrum[2 * int(440 / (RATE / FRAMES)) : 6 * int(440 / (RATE / FRAMES))].sum()
    assert harmonics > fundamental * 0.2


def test_low_pass_removes_high_tones() -> None:
    chain = Chain(RATE)
    chain.configure({"filter": 1.0}, kind="lowpass", cutoff=400.0)
    high = tone(6000.0)
    low = tone(200.0)
    for _ in range(6):
        quiet = chain.process(high)
    for _ in range(6):
        loud = chain.process(low)
    assert rms(quiet) < rms(high) * 0.2
    assert rms(loud) > rms(low) * 0.5


def test_high_pass_removes_low_tones() -> None:
    chain = Chain(RATE)
    chain.configure({"filter": 1.0}, kind="highpass", cutoff=2000.0)
    low = tone(150.0)
    high = tone(6000.0)
    for _ in range(6):
        quiet = chain.process(low)
    for _ in range(6):
        loud = chain.process(high)
    assert rms(quiet) < rms(low) * 0.3
    assert rms(loud) > rms(high) * 0.5


def test_delay_repeats_the_signal_later() -> None:
    chain = chain_with(delay=0.8)
    impulse = np.zeros((FRAMES, 2), dtype=np.float32)
    impulse[0, :] = 0.8
    blocks = [chain.process(impulse)]
    for _ in range(30):
        blocks.append(chain.process(np.zeros((FRAMES, 2), dtype=np.float32)))
    output = np.concatenate(blocks)
    start = int(0.26 * RATE)
    stop = int(0.31 * RATE)
    assert float(np.abs(output[start:stop]).max()) > 0.05


def test_reverb_leaves_a_tail() -> None:
    chain = chain_with(reverb=0.9)
    impulse = np.zeros((FRAMES, 2), dtype=np.float32)
    impulse[0, :] = 0.9
    first = chain.process(impulse)
    assert float(np.abs(first).max()) > 0.0
    later = np.concatenate(
        [chain.process(np.zeros((FRAMES, 2), dtype=np.float32)) for _ in range(12)]
    )
    assert rms(later) > 0.001


def test_tremolo_moves_the_level() -> None:
    chain = chain_with(tremolo=1.0)
    blocks = [chain.process(tone(440.0)) for _ in range(60)]
    output = np.concatenate(blocks)[:, 0]
    levels = [float(np.abs(output[index : index + 256]).max()) for index in range(0, len(output) - 256, 256)]
    assert max(levels) - min(levels) > 0.2


def test_chorus_changes_the_signal_but_stays_bounded() -> None:
    block = tone()
    chain = chain_with(chorus=0.6)
    out = np.concatenate([chain.process(block) for _ in range(8)])
    assert float(np.abs(out).max()) <= 1.0
    assert not np.allclose(out[2048:], np.concatenate([block] * 8)[2048:])


def test_order_ignores_unknown_names() -> None:
    chain = Chain(RATE)
    chain.configure({}, order=["reverb", "nope", "delay"], kind="lowpass", cutoff=1000.0)
    assert chain.order == ("reverb", "delay", "drive", "filter", "chorus", "tremolo")
    assert chain.kind == "lowpass"
    assert chain.cutoff == pytest.approx(1000.0)


def test_settings_clamp_effects_and_cutoff(tmp_path) -> None:
    settings = Settings(tmp_path / "settings.json")
    settings.update(
        effects={"reverb": 3.0, "drive": -2.0, "bogus": 1.0},
        effect_cutoff=999999,
        effect_filter="nonsense",
    )
    state = settings.get("effects")
    assert state["reverb"] == 1.0
    assert state["drive"] == 0.0
    assert "bogus" not in state
    assert settings.get("effect_cutoff") == 12000.0
    assert settings.get("effect_filter") == "off"


def test_engine_runs_the_chain_on_its_output() -> None:
    engine = AudioEngine(master_volume=1.0)
    engine.configure_effects({"drive": 0.9}, EFFECTS_ORDER, "off", 2400.0)
    block = tone()
    engine.start_voice("C3", np.tile(block, (20, 1)), 1.0)
    first = engine._render(FRAMES)
    assert rms(first) > 0
    engine.stop_all()
    quiet = engine._render(FRAMES)
    assert rms(quiet) < rms(first)
    engine.close()


EFFECTS_ORDER = ["drive", "filter", "chorus", "tremolo", "delay", "reverb"]
