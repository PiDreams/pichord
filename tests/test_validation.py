from __future__ import annotations

from pathlib import Path

import pytest

from app import config
from app.library import validation
from app.library.validation import (
    ValidationError,
    resolve_inside,
    sanitize_display_name,
    sanitize_filename,
    validate_sample_file,
)


def test_filename_strips_directories() -> None:
    assert sanitize_filename("../../samples/kick.wav") == "kick.wav"
    assert sanitize_filename(r"..\..\samples\snare.wav") == "snare.wav"


def test_filename_replaces_invalid_characters() -> None:
    assert sanitize_filename('my:beat?.wav') == "my_beat_.wav"


def test_filename_handles_reserved_names() -> None:
    assert sanitize_filename("CON.wav").startswith("CON_")


def test_filename_trims_long_stems() -> None:
    result = sanitize_filename("a" * 200 + ".wav")
    assert len(result) <= 84
    assert result.endswith(".wav")


def test_display_name_is_readable() -> None:
    assert sanitize_display_name("  hello   world  ") == "hello world"
    assert sanitize_display_name("   ") == "Untitled sample"


def test_validate_rejects_wrong_format(tmp_path: Path) -> None:
    target = tmp_path / "notes.txt"
    target.write_text("hello")
    with pytest.raises(ValidationError) as error:
        validate_sample_file(target)
    assert error.value.code == "unsupported_format"


def test_validate_rejects_empty_file(tmp_path: Path) -> None:
    target = tmp_path / "empty.wav"
    target.write_bytes(b"")
    with pytest.raises(ValidationError) as error:
        validate_sample_file(target)
    assert error.value.code == "empty"


def test_validate_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValidationError) as error:
        validate_sample_file(tmp_path / "gone.wav")
    assert error.value.code == "missing"


def test_validate_enforces_size_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "big.wav"
    target.write_bytes(b"a" * 4096)
    monkeypatch.setattr(validation, "MAX_SAMPLE_BYTES", 1024)
    with pytest.raises(ValidationError) as error:
        validate_sample_file(target)
    assert error.value.code == "too_large"


def test_validate_accepts_supported_file(wav_file: Path) -> None:
    size = validate_sample_file(wav_file)
    assert size > 0
    assert size <= config.MAX_SAMPLE_BYTES


def test_resolve_inside_blocks_traversal(tmp_path: Path) -> None:
    root = tmp_path / "samples"
    root.mkdir()
    with pytest.raises(ValidationError):
        resolve_inside(root, "../secrets.txt")
    assert resolve_inside(root, "drums/kick.wav").parent == (root / "drums").resolve()
