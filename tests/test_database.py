from __future__ import annotations

from app.storage.database import SCHEMA_VERSION, Database


def test_migrates_to_current_version(database: Database) -> None:
    assert database.schema_version() == SCHEMA_VERSION


def test_migrate_is_idempotent(database: Database) -> None:
    assert database.migrate() == SCHEMA_VERSION
    assert database.migrate() == SCHEMA_VERSION


def test_expected_tables_exist(database: Database) -> None:
    with database.session() as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
        ).fetchall()
    names = {str(row["name"]) for row in rows}
    assert {"samples", "key_mappings", "upload_queue"} <= names


def test_transaction_rolls_back_on_error(database: Database) -> None:
    with database.session() as connection:
        connection.execute(
            "INSERT INTO samples (id, name, filename, format, size, duration, sample_rate, channels, folder, fingerprint, added_at, updated_at) "
            "VALUES ('one', 'One', 'one.wav', 'wav', 10, 1.0, 44100, 1, '', 'fp', 'now', 'now')"
        )
    try:
        with database.session() as connection:
            connection.execute("DELETE FROM samples")
            raise RuntimeError("stop")
    except RuntimeError:
        pass
    with database.session() as connection:
        count = connection.execute("SELECT COUNT(*) AS total FROM samples").fetchone()["total"]
    assert count == 1


def test_sample_rows_are_independent_of_audio_files(database: Database) -> None:
    with database.session() as connection:
        connection.execute(
            "INSERT INTO samples (id, name, filename, format, size, duration, sample_rate, channels, folder, fingerprint, added_at, updated_at) "
            "VALUES ('two', 'Two', 'two.wav', 'wav', 10, 1.0, 44100, 1, '', 'fp2', 'now', 'now')"
        )
        connection.execute(
            "INSERT INTO key_mappings (key_id, sample_id, volume, updated_at) VALUES ('C3', 'two', 1.0, 'now')"
        )
        connection.execute("DELETE FROM samples WHERE id = 'two'")
        row = connection.execute("SELECT sample_id FROM key_mappings WHERE key_id = 'C3'").fetchone()
    assert row["sample_id"] is None
