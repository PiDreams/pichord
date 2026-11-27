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
