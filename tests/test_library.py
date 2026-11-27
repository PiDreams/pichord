from __future__ import annotations

from pathlib import Path

import pytest

from app.library.library import Library
from app.library.validation import ValidationError
from tests.conftest import write_wav


def test_import_adds_sample(library: Library, wav_file: Path, paths) -> None:
    sample = library.import_file(wav_file)
    assert sample.name == "kick"
    assert sample.format == "wav"
    assert sample.size == wav_file.stat().st_size
    assert sample.duration == pytest.approx(0.5, rel=0.05)
    assert sample.filename == "kick.wav"
    assert (paths.samples / sample.filename).exists()
    assert wav_file.exists()
    assert [item.id for item in library.list()] == [sample.id]


def test_import_rejects_duplicate(library: Library, wav_file: Path) -> None:
    library.import_file(wav_file)
    with pytest.raises(ValidationError) as error:
        library.import_file(wav_file)
    assert error.value.code == "duplicate"


def test_import_allows_duplicate_on_request(library: Library, wav_file: Path) -> None:
    first = library.import_file(wav_file)
    second = library.import_file(wav_file, allow_duplicate=True)
    assert first.id != second.id
    assert first.filename == "kick.wav"
    assert second.filename == "kick 2.wav"


def test_import_keeps_same_named_files_separate(library: Library, tmp_path: Path) -> None:
    first = write_wav(tmp_path / "one" / "tone.wav", frequency=440)
    second = write_wav(tmp_path / "two" / "tone.wav", frequency=660)
    library.import_file(first)
    sample = library.import_file(second)
    assert sample.filename == "tone 2.wav"


def test_import_rejects_unsupported(library: Library, tmp_path: Path) -> None:
    target = tmp_path / "readme.txt"
    target.write_text("nope")
    with pytest.raises(ValidationError):
        library.import_file(target)


def test_rename_updates_file(library: Library, wav_file: Path, paths) -> None:
    sample = library.import_file(wav_file)
    renamed = library.rename(sample.id, "Deep Kick")
    assert renamed.name == "Deep Kick"
    assert renamed.filename == "Deep Kick.wav"
    assert (paths.samples / "Deep Kick.wav").exists()
    assert not (paths.samples / "kick.wav").exists()


def test_rename_keeps_extension(library: Library, wav_file: Path) -> None:
    sample = library.import_file(wav_file)
    renamed = library.rename(sample.id, "bass.mp3")
    assert renamed.name == "bass.mp3"
    assert renamed.filename.endswith(".wav")
    assert "mp3" not in Path(renamed.filename).suffix


def test_delete_removes_row_and_file(library: Library, wav_file: Path, paths) -> None:
    sample = library.import_file(wav_file)
    library.delete(sample.id)
    assert library.get(sample.id) is None
    assert not (paths.samples / sample.filename).exists()


def test_delete_blocks_playing_sample(library: Library, wav_file: Path) -> None:
    sample = library.import_file(wav_file)
    with pytest.raises(ValidationError) as error:
        library.delete(sample.id, playing={sample.id})
    assert error.value.code == "playing"
    assert library.get(sample.id) is not None


def test_search_and_sort(library: Library, tmp_path: Path) -> None:
    write_wav(tmp_path / "alpha.wav", seconds=0.2, frequency=200)
    write_wav(tmp_path / "beta.wav", seconds=0.6, frequency=400)
    library.import_file(tmp_path / "alpha.wav")
    library.import_file(tmp_path / "beta.wav")
    assert [sample.name for sample in library.list(search="bet")] == ["beta"]
    assert [sample.name for sample in library.list(sort="duration")] == ["beta", "alpha"]
    assert [sample.name for sample in library.list(sort="size")] == ["beta", "alpha"]


def test_folders_and_move(library: Library, wav_file: Path, paths) -> None:
    folder = library.create_folder("drums")
    assert folder == "drums"
    sample = library.import_file(wav_file, folder="drums")
    assert sample.folder == "drums"
    assert "drums" in library.folders()
    moved = library.move(sample.id, "")
    assert moved.folder == ""
    assert (paths.samples / moved.filename).exists()


def test_rename_updates_queued_upload(library: Library, wav_file: Path, paths, database) -> None:
    sample = library.import_file(wav_file)
    from app.sharing.queue import UploadQueue

    queue = UploadQueue(database)
    entry = queue.enqueue(sample.id, sample.path(paths), sample.size, sample.name)
    library.rename(sample.id, "New Name")
    updated = queue.get(entry.id)
    assert updated is not None
    assert updated.file_path.endswith("New Name.wav")
