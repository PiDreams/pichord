from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from app.audio import soundfont
from app.audio.engine import AudioEngine, AudioError


class FakeSynth:
    instances: list[FakeSynth] = []

    def __init__(self, samplerate: float = 44100.0):
        self.rate = samplerate
        self.calls: list[tuple] = []
        self.deleted = False
        FakeSynth.instances.append(self)

    def sfload(self, path: str) -> int:
        self.calls.append(("sfload", path))
        return 1

    def program_select(self, chan: int, sfid: int, bank: int, preset: int) -> int:
        self.calls.append(("program", chan, sfid, bank, preset))
        return 0

    def noteon(self, chan: int, note: int, velocity: int) -> None:
        self.calls.append(("on", chan, note, velocity))

    def noteoff(self, chan: int, note: int) -> None:
        self.calls.append(("off", chan, note))

    def get_samples(self, count: int) -> np.ndarray:
        return np.full(count * 2, 16384, dtype=np.int16)

    def system_reset(self) -> None:
        self.calls.append(("reset",))

    def delete(self) -> None:
        self.deleted = True


class FakeModule:
    Synth = FakeSynth


@pytest.fixture
def sf2(tmp_path: Path) -> Path:
    path = tmp_path / "bank.sf2"
    path.write_bytes(b"RIFF")
    return path


@pytest.fixture
def fake(monkeypatch) -> type[FakeSynth]:
    soundfont.forget()
    FakeSynth.instances.clear()
    monkeypatch.setattr(soundfont, "module", lambda: FakeModule)
    yield FakeSynth
    soundfont.forget()


def test_status_without_the_library(monkeypatch) -> None:
    monkeypatch.setattr(soundfont, "module", lambda: None)
    ok, detail = soundfont.status()
    assert ok is False
    assert "pyfluidsynth" in detail


def test_status_without_a_soundfont(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(soundfont, "module", lambda: FakeModule)
    monkeypatch.setattr(soundfont, "search_folders", lambda: (tmp_path / "none",))
    monkeypatch.setattr(soundfont, "SYSTEM_PATHS", ())
    ok, detail = soundfont.status()
    assert ok is False
    assert ".sf2" in detail


def test_status_reports_a_found_bank(monkeypatch, sf2: Path) -> None:
    monkeypatch.setattr(soundfont, "module", lambda: FakeModule)
    ok, detail = soundfont.status(str(sf2))
    assert ok is True
    assert "bank.sf2" in detail


def test_custom_path_wins_and_missing_paths_are_ignored(sf2: Path) -> None:
    assert soundfont.soundfont_path(str(sf2)) == sf2
    assert soundfont.soundfont_path("/nope/missing.sf2") is None


def test_render_drives_the_synth(fake, sf2: Path) -> None:
    data = soundfont.render(2, 60, 44100, str(sf2), seconds=0.2)
    assert data is not None
    assert data.shape == (8820, 2)
    assert data.dtype == np.float32
    assert float(np.max(np.abs(data))) == pytest.approx(0.12, rel=0.01)
    synth = FakeSynth.instances[0]
    assert synth.deleted is False
    assert ("reset",) in synth.calls
    assert len([call for call in synth.calls if call[0] == "sfload"]) == 1
    assert ("program", 0, 1, 0, soundfont.program_for(2)) in synth.calls
    assert ("on", 0, 60, 100) in synth.calls
    assert ("off", 0, 60) in synth.calls


def test_render_without_the_library_returns_none(monkeypatch, sf2: Path) -> None:
    monkeypatch.setattr(soundfont, "module", lambda: None)
    assert soundfont.render(0, 60, 44100, str(sf2)) is None


def test_render_with_a_bad_bank_returns_none(fake, sf2: Path, monkeypatch) -> None:
    monkeypatch.setattr(FakeSynth, "sfload", lambda self, path: -1)
    assert soundfont.render(0, 60, 44100, str(sf2)) is None


def test_the_bank_is_loaded_once_for_many_notes(fake, sf2: Path) -> None:
    soundfont.render(0, 60, 44100, str(sf2), seconds=0.1)
    soundfont.render(4, 64, 44100, str(sf2), seconds=0.1)
    soundfont.render(0, 60, 44100, str(sf2), seconds=0.1)
    assert len(FakeSynth.instances) == 1
    assert len([call for call in FakeSynth.instances[0].calls if call[0] == "sfload"]) == 1


def test_engine_reports_a_missing_soundfont(monkeypatch, sf2: Path) -> None:
    monkeypatch.setattr(soundfont, "module", lambda: None)
    engine = AudioEngine()
    engine.available = True
    with pytest.raises(AudioError) as error:
        engine.play_note("C3", "SoundFont", 48, 1.0, preset=0)
    assert "pyfluidsynth" in error.value.message


def test_engine_caches_rendered_notes(fake, sf2: Path) -> None:
    engine = AudioEngine()
    engine.available = True
    engine.play_note("C3", "SoundFont", 48, 1.0, preset=1, soundfont_path=str(sf2))
    engine.play_note("C3", "SoundFont", 48, 1.0, preset=1, soundfont_path=str(sf2))
    assert len(FakeSynth.instances) == 1
    engine.stop_all()


def test_unknown_instrument_falls_back_to_the_first_patch() -> None:
    assert soundfont.program_for(0) == 81
    assert soundfont.program_for(99) == 81
