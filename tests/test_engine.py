from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from app.audio.engine import AudioEngine, AudioError, resample
from tests.conftest import write_wav


def test_resample_doubles_frames() -> None:
    data = np.zeros((100, 2), dtype=np.float32)
    result = resample(data, 22050, 44100)
    assert result.shape == (200, 2)
    assert result.dtype == np.float32


def test_resample_same_rate_is_unchanged() -> None:
    data = np.ones((50, 2), dtype=np.float32)
    assert resample(data, 44100, 44100) is data


def test_render_mixes_voice() -> None:
    engine = AudioEngine(master_volume=0.5)
    engine.start_voice("C3", np.full((100, 2), 0.5, dtype=np.float32), 1.0)
    block = engine._render(40)
    assert block.shape == (40, 2)
    assert block[0, 0] == pytest.approx(0.25, rel=0.01)
    assert engine.voice_count == 1


def test_voice_finishes_after_last_frame() -> None:
    engine = AudioEngine(master_volume=1.0)
    engine.start_voice("C3", np.ones((50, 2), dtype=np.float32), 1.0)
    engine._render(50)
    assert engine.voice_count == 0
    assert engine._render(10).max() == 0


def test_master_volume_is_clamped() -> None:
    engine = AudioEngine(master_volume=0.4)
    engine.set_master_volume(3.0)
    assert engine.master_volume == pytest.approx(1.0)
    engine.set_master_volume("quiet")
    assert engine.master_volume == pytest.approx(1.0)


def test_stop_all_clears_voices() -> None:
    engine = AudioEngine()
    engine.start_voice("C3", np.ones((10, 2), dtype=np.float32))
    engine.start_voice("D3", np.ones((10, 2), dtype=np.float32))
    engine.stop_all()
    assert engine.voice_count == 0


def test_load_reads_wav(wav_file: Path) -> None:
    engine = AudioEngine(sample_rate=44100)
    data = engine.load(wav_file)
    assert data.shape[1] == 2
    assert data.shape[0] > 0
    assert engine.load(wav_file) is data


def test_load_missing_file_raises(tmp_path: Path) -> None:
    engine = AudioEngine()
    with pytest.raises(AudioError):
        engine.load(tmp_path / "gone.wav")


def test_trigger_without_device_raises() -> None:
    engine = AudioEngine()
    with pytest.raises(AudioError):
        engine.trigger("C3", Path("nothing.wav"))
