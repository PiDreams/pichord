from __future__ import annotations

from pathlib import Path

import pytest

from app.library.metadata import read_audio_info
from app.library.validation import ValidationError
from tests.conftest import write_wav


def test_reads_wav_metadata(tmp_path: Path) -> None:
    target = write_wav(tmp_path / "tone.wav", seconds=1.5, rate=48000, channels=2)
    info = read_audio_info(target)
    assert info.sample_rate == 48000
    assert info.channels == 2
    assert info.frames == 72000
    assert info.duration == pytest.approx(1.5, rel=0.01)


def test_rejects_unreadable_audio(tmp_path: Path) -> None:
    target = tmp_path / "broken.wav"
    target.write_bytes(b"not audio at all")
    with pytest.raises(ValidationError) as error:
        read_audio_info(target)
    assert error.value.code == "unreadable"
