from __future__ import annotations

from dataclasses import dataclass

from app.clock import utc_now
from app.library.validation import ValidationError
from app.storage.database import Database

PAD_ROWS = (
    ("C3", "C#3", "D3", "D#3", "E3", "F3", "F#3", "G3"),
    ("G#3", "A3", "A#3", "B3", "C4", "C#4", "D4", "D#4"),
)
PAD_IDS = tuple(label for row in PAD_ROWS for label in row)
PAD_KEYS = dict(zip("12345678qwertyui", PAD_IDS, strict=True))
PAD_SHORTCUTS = {pad: key for key, pad in PAD_KEYS.items()}


@dataclass(frozen=True)
class KeyAssignment:
    key_id: str
    sample_id: str | None
    volume: float


class KeyMap:
    def __init__(self, database: Database):
        self.database = database

    def load(self) -> dict[str, KeyAssignment]:
        with self.database.session() as connection:
            rows = connection.execute("SELECT * FROM key_mappings").fetchall()
        assignments = {
            str(row["key_id"]): KeyAssignment(
                key_id=str(row["key_id"]),
                sample_id=str(row["sample_id"]) if row["sample_id"] else None,
                volume=float(row["volume"]),
            )
            for row in rows
        }
        return {key: assignments.get(key, KeyAssignment(key, None, 1.0)) for key in PAD_IDS}

    def assign(self, key_id: str, sample_id: str | None, volume: float = 1.0, allow_duplicate: bool = False) -> None:
        if key_id not in PAD_IDS:
            raise ValidationError("That key is not part of the PiChord layout.", "unknown_key")
        if sample_id is not None and not allow_duplicate:
            for assignment in self.load().values():
                if assignment.sample_id == sample_id and assignment.key_id != key_id:
                    raise ValidationError(
                        f"That sample is already assigned to {assignment.key_id}.",
                        "duplicate_assignment",
                    )
        level = max(0.0, min(1.0, float(volume)))
        with self.database.session() as connection:
            connection.execute(
                """
                INSERT INTO key_mappings (key_id, sample_id, volume, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key_id) DO UPDATE SET
                    sample_id = excluded.sample_id,
                    volume = excluded.volume,
                    updated_at = excluded.updated_at
                """,
                (key_id, sample_id, level, utc_now()),
            )

    def clear(self, key_id: str) -> None:
        if key_id not in PAD_IDS:
            raise ValidationError("That key is not part of the PiChord layout.", "unknown_key")
        with self.database.session() as connection:
            connection.execute("DELETE FROM key_mappings WHERE key_id = ?", (key_id,))

    def sample_for(self, key_id: str) -> str | None:
        with self.database.session() as connection:
            row = connection.execute(
                "SELECT sample_id FROM key_mappings WHERE key_id = ?", (key_id,)
            ).fetchone()
        if row is None or row["sample_id"] is None:
            return None
        return str(row["sample_id"])

    def key_for_sample(self, sample_id: str) -> str | None:
        with self.database.session() as connection:
            row = connection.execute(
                "SELECT key_id FROM key_mappings WHERE sample_id = ? ORDER BY key_id LIMIT 1",
                (sample_id,),
            ).fetchone()
        return str(row["key_id"]) if row else None

    def assigned_count(self) -> int:
        with self.database.session() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM key_mappings WHERE sample_id IS NOT NULL"
            ).fetchone()
        return int(row["total"])
