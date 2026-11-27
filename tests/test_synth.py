from __future__ import annotations

import numpy as np
import pytest

from app.audio import synth


def test_frequency_matches_equal_temperament() -> None:
    assert synth.frequency(69) == pytest.approx(440.0, rel=1e-6)
    assert synth.frequency(48) == pytest.approx(130.81, rel=1e-3)
    assert synth.frequency(60) == pytest.approx(261.63, rel=1e-3)


@pytest.mark.parametrize("voice", synth.VOICES)
def test_every_voice_renders_audible_stereo(voice: str) -> None:
    data = synth.render(voice, 60, 44100)
    assert data.shape[1] == 2
    assert data.dtype == np.float32
    assert data.shape[0] == int(44100 * synth.SECONDS)
    peak = float(np.max(np.abs(data)))
    assert 0.3 <= peak <= synth.PEAK + 1e-3
    assert float(np.abs(data[:2048]).max()) > 0.01


@pytest.mark.parametrize("voice", synth.VOICES)
def test_voices_start_and_end_cleanly(voice: str) -> None:
    data = synth.render(voice, 60, 44100)
    assert abs(float(data[0, 0])) < 0.02
    assert abs(float(data[-1, 0])) < 0.02


def test_pitch_follows_the_note() -> None:
    data = synth.render("Sine", 48, 44100)
    mono = data[:, 0].astype(np.float64)
    start, end = int(0.05 * 44100), int(0.45 * 44100)
    window = mono[start:end] * np.hanning(end - start)
    spectrum = np.abs(np.fft.rfft(window))
    peak_hz = np.fft.rfftfreq(window.shape[0], 1 / 44100)[int(np.argmax(spectrum))]
    assert peak_hz == pytest.approx(130.81, rel=0.02)


def test_higher_notes_render_at_higher_pitch() -> None:
    low = synth.render("Sine", 48, 44100)[:, 0]
    high = synth.render("Sine", 60, 44100)[:, 0]

    def dominant(signal: np.ndarray) -> float:
        spectrum = np.abs(np.fft.rfft(signal * np.hanning(signal.shape[0])))
        return float(np.fft.rfftfreq(signal.shape[0], 1 / 44100)[int(np.argmax(spectrum))])

    assert dominant(high) > dominant(low) * 1.8


def test_unknown_voice_falls_back_to_a_tone() -> None:
    data = synth.render("Nonsense", 60, 44100)
    assert data.shape[1] == 2
    assert float(np.max(np.abs(data))) > 0.1


def _energy(data: np.ndarray, start: float, end: float, rate: int = 44100) -> float:
    chunk = data[int(start * rate) : int(end * rate), 0]
    return float(np.sqrt(np.mean(np.square(chunk))))


def test_slow_attack_comes_in_later() -> None:
    fast = synth.render("Saw", 60, 44100, {"attack": 0.001})
    slow = synth.render("Saw", 60, 44100, {"attack": 0.6})
    assert _energy(slow, 0.0, 0.1) < _energy(fast, 0.0, 0.1) * 0.4
    assert _energy(slow, 0.6, 0.9) > _energy(fast, 0.6, 0.9) * 0.5


def test_cutoff_darkens_the_tone() -> None:
    dark = synth.render("Saw", 60, 44100, {"cutoff": 300.0})
    bright = synth.render("Saw", 60, 44100, {"cutoff": 9000.0})
    dark_high = np.abs(np.fft.rfft(dark[22050:, 0])).sum()
    bright_high = np.abs(np.fft.rfft(bright[22050:, 0])).sum()
    assert dark_high < bright_high * 0.5


def test_resonance_changes_the_filter_response() -> None:
    flat = synth.render("Square", 48, 44100, {"cutoff": 800.0, "resonance": 0.7})
    peaky = synth.render("Square", 48, 44100, {"cutoff": 800.0, "resonance": 7.0})
    assert not np.allclose(flat[:, 0], peaky[:, 0])
    assert float(np.abs(peaky).max()) <= synth.PEAK + 1e-3


def test_unison_detune_adds_beating() -> None:
    steady = synth.render("Saw", 60, 44100, {"unison": 4, "detune": 0.0})
    wide = synth.render("Saw", 60, 44100, {"unison": 4, "detune": 20.0})
    windows = [
        float(np.abs(wide[index : index + 2048, 0]).max())
        for index in range(20000, 40000, 2048)
    ]
    steady_windows = [
        float(np.abs(steady[index : index + 2048, 0]).max())
        for index in range(20000, 40000, 2048)
    ]
    assert np.std(windows) > np.std(steady_windows) * 1.5


def test_fm_ratio_moves_the_sidebands() -> None:
    low = synth.render("FM Bell", 60, 44100, {"fm_ratio": 1.0, "fm_index": 4.0})
    high = synth.render("FM Bell", 60, 44100, {"fm_ratio": 7.0, "fm_index": 4.0})

    def centroid(data: np.ndarray) -> float:
        chunk = data[4410:22050, 0].astype(np.float64)
        spectrum = np.abs(np.fft.rfft(chunk))
        freqs = np.fft.rfftfreq(chunk.shape[0], 1 / 44100)
        return float((spectrum * freqs).sum() / max(spectrum.sum(), 1e-9))

    assert centroid(high) > centroid(low) * 1.3


def test_parameters_are_clamped_to_their_ranges() -> None:
    values = synth.clean_params({"attack": -5, "cutoff": 999999, "unison": 99}, "Saw")
    assert values["attack"] == 0.0
    assert values["cutoff"] == 12000.0
    assert values["unison"] == 4.0
