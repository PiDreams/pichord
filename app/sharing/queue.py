from __future__ import annotations

import hashlib
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.clock import shift_seconds, utc_now
from app.config import SHARING_MAX_ATTEMPTS
from app.library.validation import ValidationError
from app.storage.database import Database

QUEUED = "queued"
UPLOADING = "uploading"
COMPLETED = "completed"
FAILED = "failed"
CANCELLED = "cancelled"

STATES = (QUEUED, UPLOADING, COMPLETED, FAILED, CANCELLED)
RETRY_BASE_SECONDS = 30
RETRY_MAX_SECONDS = 1800


@dataclass(frozen=True)
class QueueEntry:
    id: str
    sample_id: str | None
    sample_name: str
    file_path: str
    file_size: int
    state: str
    attempts: int
    progress: float
    remote_id: str | None
    error: str | None
    permanent: bool
    idempotency_key: str
    next_attempt_at: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "QueueEntry":
        return cls(
            id=str(row["id"]),
            sample_id=str(row["sample_id"]) if row["sample_id"] else None,
            sample_name=str(row["sample_name"] or ""),
            file_path=str(row["file_path"]),
            file_size=int(row["file_size"]),
            state=str(row["state"]),
            attempts=int(row["attempts"]),
            progress=float(row["progress"]),
            remote_id=str(row["remote_id"]) if row["remote_id"] else None,
            error=str(row["error"]) if row["error"] else None,
            permanent=bool(row["permanent"]),
            idempotency_key=str(row["idempotency_key"]),
            next_attempt_at=str(row["next_attempt_at"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @property
    def waiting(self) -> bool:
        return self.state == QUEUED


def idempotency_key(sample_id: str | None, file_path: str, size: int) -> str:
    identity = f"{sample_id or Path(file_path).name}|{Path(file_path).name}|{size}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


class UploadQueue:
    def __init__(self, database: Database):
        self.database = database

    def enqueue(self, sample_id: str | None, file_path: str, size: int, sample_name: str = "") -> QueueEntry:
        path = Path(file_path)
        if not path.exists():
            raise ValidationError("That sample file is not available.", "missing")
        if size <= 0 or size > 1024 * 1024 * 1024:
            raise ValidationError("That file size cannot be uploaded.", "invalid_size")
        key = idempotency_key(sample_id, str(path), size)
        with self.database.session() as connection:
            row = connection.execute(
                "SELECT * FROM upload_queue WHERE idempotency_key = ?", (key,)
            ).fetchone()
            stamp = utc_now()
            if row is not None:
                entry = QueueEntry.from_row(row)
                if entry.state in (QUEUED, UPLOADING, COMPLETED):
                    return entry
                entry_id = entry.id
                connection.execute(
                    """
                    UPDATE upload_queue SET state = ?, attempts = 0, progress = 0,
                        error = NULL, permanent = 0, next_attempt_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (QUEUED, stamp, stamp, entry_id),
                )
            else:
                entry_id = uuid.uuid4().hex
                connection.execute(
                    """
                    INSERT INTO upload_queue
                    (id, sample_id, sample_name, file_path, file_size, state, attempts, progress,
                     remote_id, error, permanent, idempotency_key, next_attempt_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0, 0, NULL, NULL, 0, ?, ?, ?, ?)
                    """,
                    (
                        entry_id,
                        sample_id,
                        sample_name or path.stem,
                        str(path),
                        int(size),
                        QUEUED,
                        key,
                        stamp,
                        stamp,
                        stamp,
                    ),
                )
        entry = self.get(entry_id)
        if entry is None:
            raise ValidationError("The upload could not be queued.", "queue_failed")
        return entry

    def get(self, entry_id: str) -> QueueEntry | None:
        with self.database.session() as connection:
            row = connection.execute("SELECT * FROM upload_queue WHERE id = ?", (entry_id,)).fetchone()
        return QueueEntry.from_row(row) if row else None

    def entries(self, state: str | None = None) -> list[QueueEntry]:
        query = "SELECT * FROM upload_queue"
        parameters: tuple[object, ...] = ()
        if state is not None:
            query += " WHERE state = ?"
            parameters = (state,)
        query += " ORDER BY created_at ASC"
        with self.database.session() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [QueueEntry.from_row(row) for row in rows]

    def due(self, now: str | None = None) -> list[QueueEntry]:
        moment = now or utc_now()
        with self.database.session() as connection:
            rows = connection.execute(
                "SELECT * FROM upload_queue WHERE state = ? AND next_attempt_at <= ? ORDER BY created_at ASC",
                (QUEUED, moment),
            ).fetchall()
        return [QueueEntry.from_row(row) for row in rows]

    def claim(self, entry_id: str) -> bool:
        with self.database.session() as connection:
            cursor = connection.execute(
                "UPDATE upload_queue SET state = ?, progress = 0, updated_at = ? WHERE id = ? AND state = ?",
                (UPLOADING, utc_now(), entry_id, QUEUED),
            )
            return cursor.rowcount == 1

    def complete(self, entry_id: str, remote_id: str) -> None:
        with self.database.session() as connection:
            connection.execute(
                """
                UPDATE upload_queue SET state = ?, progress = 1, remote_id = ?, error = NULL,
                    permanent = 0, updated_at = ?
                WHERE id = ?
                """,
                (COMPLETED, remote_id, utc_now(), entry_id),
            )

    def fail(self, entry_id: str, message: str, retryable: bool = True, now: str | None = None) -> QueueEntry:
        entry = self.get(entry_id)
        if entry is None:
            raise ValidationError("That upload is not in the queue.", "missing")
        attempts = entry.attempts + 1
        stamp = now or utc_now()
        if retryable and attempts < SHARING_MAX_ATTEMPTS:
            delay = min(RETRY_BASE_SECONDS * (2 ** (attempts - 1)), RETRY_MAX_SECONDS)
            with self.database.session() as connection:
                connection.execute(
                    """
                    UPDATE upload_queue SET state = ?, attempts = ?, error = ?, permanent = 0,
                        next_attempt_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (QUEUED, attempts, message, shift_seconds(stamp, delay), stamp, entry_id),
                )
        else:
            with self.database.session() as connection:
                connection.execute(
                    """
                    UPDATE upload_queue SET state = ?, attempts = ?, error = ?, permanent = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (FAILED, attempts, message, 0 if retryable else 1, stamp, entry_id),
                )
        updated = self.get(entry_id)
        if updated is None:
            raise ValidationError("That upload is not in the queue.", "missing")
        return updated

    def cancel(self, entry_id: str) -> None:
        entry = self.get(entry_id)
        if entry is None:
            raise ValidationError("That upload is not in the queue.", "missing")
        if entry.state == COMPLETED:
            raise ValidationError("That upload has already finished.", "completed")
        if entry.state == UPLOADING:
            raise ValidationError("Wait for the current upload to finish before cancelling.", "busy")
        with self.database.session() as connection:
            connection.execute(
                "UPDATE upload_queue SET state = ?, progress = 0, updated_at = ? WHERE id = ?",
                (CANCELLED, utc_now(), entry_id),
            )

    def retry(self, entry_id: str) -> None:
        entry = self.get(entry_id)
        if entry is None:
            raise ValidationError("That upload is not in the queue.", "missing")
        if entry.state not in (FAILED, CANCELLED):
            raise ValidationError("That upload cannot be retried yet.", "invalid_state")
        stamp = utc_now()
        with self.database.session() as connection:
            connection.execute(
                """
                UPDATE upload_queue SET state = ?, attempts = 0, error = NULL, permanent = 0,
                    next_attempt_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (QUEUED, stamp, stamp, entry_id),
            )

    def recover_interrupted(self) -> int:
        with self.database.session() as connection:
            cursor = connection.execute(
                """
                UPDATE upload_queue SET state = ?, progress = 0, updated_at = ?
                WHERE state = ?
                """,
                (QUEUED, utc_now(), UPLOADING),
            )
            return int(cursor.rowcount)

    def clear_finished(self) -> int:
        with self.database.session() as connection:
            cursor = connection.execute(
                "DELETE FROM upload_queue WHERE state IN (?, ?)", (COMPLETED, CANCELLED)
            )
            return int(cursor.rowcount)

    def set_progress(self, entry_id: str, progress: float) -> None:
        with self.database.session() as connection:
            connection.execute(
                "UPDATE upload_queue SET progress = ?, updated_at = ? WHERE id = ? AND state = ?",
                (max(0.0, min(1.0, float(progress))), utc_now(), entry_id, UPLOADING),
            )

    def stats(self) -> dict[str, int]:
        counts = {state: 0 for state in STATES}
        with self.database.session() as connection:
            rows = connection.execute(
                "SELECT state, COUNT(*) AS total FROM upload_queue GROUP BY state"
            ).fetchall()
        for row in rows:
            counts[str(row["state"])] = int(row["total"])
        return counts

    def waiting_count(self) -> int:
        return len(self.due())
