from __future__ import annotations

from pathlib import Path

from app.input.keymap import PAD_IDS, KeyMap
from app.library import starters
from app.library.library import Library
from app.storage.database import Database
from tests.conftest import write_wav


def test_bundled_sounds_are_present():
    assert starters.available()
    for pad_id in PAD_IDS:
        path = starters.sound_path(pad_id)
        assert path.exists(), pad_id
        assert path.stat().st_size > 0


def test_install_fills_every_pad(library: Library, database: Database):
    keys = KeyMap(database)
    added = starters.install(library, keys)
    assert added == len(PAD_IDS)
    assert keys.assigned_count() == len(PAD_IDS)
    for assignment in keys.load().values():
        assert assignment.sample_id


def test_install_is_idempotent(library: Library, database: Database):
    keys = KeyMap(database)
    starters.install(library, keys)
    assert starters.install(library, keys) == 0
    assert len(library.list()) == len(PAD_IDS)


def test_install_keeps_existing_assignments(library: Library, database: Database, tmp_path: Path):
    keys = KeyMap(database)
    source = write_wav(tmp_path / "source" / "mine.wav")
    mine = library.import_file(source)
    keys.assign("C3", mine.id)
    added = starters.install(library, keys)
    assert added == len(PAD_IDS) - 1
    assert keys.load()["C3"].sample_id == mine.id


def test_starter_samples_land_in_their_own_folder(library: Library, database: Database):
    keys = KeyMap(database)
    starters.install(library, keys)
    samples = library.list()
    assert {sample.folder for sample in samples} == {starters.STARTER_FOLDER}
    assert all(sample.name.endswith("pluck") for sample in samples)
    assert len({sample.fingerprint for sample in samples}) == len(PAD_IDS)


def test_installed_files_exist_on_disk(paths, library: Library, database: Database):
    keys = KeyMap(database)
    starters.install(library, keys)
    for sample in library.list():
        assert sample.path(paths).exists()
