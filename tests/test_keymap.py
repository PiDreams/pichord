from __future__ import annotations

import pytest

from app.input.keymap import PAD_IDS, PAD_ROWS, KeyMap
from app.library.validation import ValidationError
from app.storage.database import Database

SAMPLE_ROWS = ("sample-1", "sample-2")


@pytest.fixture
def samples(database: Database) -> Database:
    with database.session() as connection:
        for identifier in SAMPLE_ROWS:
            connection.execute(
                """
                INSERT INTO samples
                (id, name, filename, format, size, duration, sample_rate, channels, folder, fingerprint, added_at, updated_at)
                VALUES (?, ?, ?, 'wav', 1024, 1.0, 44100, 1, '', ?, 'now', 'now')
                """,
                (identifier, identifier, f"{identifier}.wav", f"fp-{identifier}"),
            )
    return database


def test_layout_has_eight_keys() -> None:
    assert len(PAD_IDS) == 8
    assert len(set(PAD_IDS)) == 8
    assert PAD_ROWS[0] == ("C3", "D3")
    assert len(PAD_ROWS[1]) == 3
    assert len(PAD_ROWS[2]) == 3


def test_assign_and_reload(samples: Database) -> None:
    keys = KeyMap(samples)
    keys.assign("C3", "sample-1", 0.6)
    assignments = keys.load()
    assert assignments["C3"].sample_id == "sample-1"
    assert assignments["C3"].volume == pytest.approx(0.6)
    assert KeyMap(samples).sample_for("C3") == "sample-1"


def test_reassign_replaces(samples: Database) -> None:
    keys = KeyMap(samples)
    keys.assign("C3", "sample-1")
    keys.assign("C3", "sample-2")
    assert keys.sample_for("C3") == "sample-2"
    assert keys.key_for_sample("sample-1") is None


def test_duplicate_assignment_blocked(samples: Database) -> None:
    keys = KeyMap(samples)
    keys.assign("C3", "sample-1")
    with pytest.raises(ValidationError) as error:
        keys.assign("D3", "sample-1")
    assert error.value.code == "duplicate_assignment"


def test_duplicate_assignment_allowed_on_request(samples: Database) -> None:
    keys = KeyMap(samples)
    keys.assign("C3", "sample-1")
    keys.assign("D3", "sample-1", allow_duplicate=True)
    assert keys.sample_for("D3") == "sample-1"


def test_clear(samples: Database) -> None:
    keys = KeyMap(samples)
    keys.assign("C3", "sample-1")
    keys.clear("C3")
    assert keys.sample_for("C3") is None
    assert keys.assigned_count() == 0


def test_unknown_key_rejected(samples: Database) -> None:
    keys = KeyMap(samples)
    with pytest.raises(ValidationError) as error:
        keys.assign("Z9", "sample-1")
    assert error.value.code == "unknown_key"
