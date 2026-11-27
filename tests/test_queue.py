from __future__ import annotations

from pathlib import Path

import pytest

from app.config import SHARING_MAX_ATTEMPTS
from app.library.validation import ValidationError
from app.sharing.queue import (
    CANCELLED,
    COMPLETED,
    FAILED,
    QUEUED,
    UPLOADING,
    UploadQueue,
)
from app.storage.database import Database

BASE_NOW = "2026-01-01T12:00:00+00:00"
LATER = "2026-01-01T12:00:31+00:00"


@pytest.fixture
def sample_file(tmp_path: Path) -> Path:
    target = tmp_path / "kick.wav"
    target.write_bytes(b"x" * 2048)
    return target


@pytest.fixture
def queue(database: Database) -> UploadQueue:
    return UploadQueue(database)


def test_enqueue_creates_waiting_entry(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048, "Kick")
    assert entry.state == QUEUED
    assert entry.attempts == 0
    assert entry.progress == 0
    assert entry.sample_name == "Kick"
    assert queue.get(entry.id) is not None


def test_enqueue_requires_existing_file(queue: UploadQueue, tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        queue.enqueue(None, str(tmp_path / "gone.wav"), 10)


def test_duplicate_enqueue_returns_same_entry(queue: UploadQueue, sample_file: Path) -> None:
    first = queue.enqueue("sample-1", str(sample_file), 2048)
    second = queue.enqueue("sample-1", str(sample_file), 2048)
    assert first.id == second.id
    assert len(queue.entries()) == 1


def test_cancelled_entry_can_be_queued_again(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.cancel(entry.id)
    again = queue.enqueue("sample-1", str(sample_file), 2048)
    assert again.id == entry.id
    assert again.state == QUEUED


def test_claim_is_exclusive(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    assert queue.claim(entry.id) is True
    assert queue.claim(entry.id) is False
    claimed = queue.get(entry.id)
    assert claimed is not None and claimed.state == UPLOADING


def test_complete_marks_progress(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.claim(entry.id)
    queue.complete(entry.id, "remote-7")
    done = queue.get(entry.id)
    assert done is not None
    assert done.state == COMPLETED
    assert done.progress == 1.0
    assert done.remote_id == "remote-7"


def test_retryable_failure_waits(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.claim(entry.id)
    updated = queue.fail(entry.id, "Server busy", retryable=True, now=BASE_NOW)
    assert updated.state == QUEUED
    assert updated.attempts == 1
    assert updated.next_attempt_at > BASE_NOW
    assert queue.due(BASE_NOW) == []
    assert [item.id for item in queue.due(LATER)] == [entry.id]


def test_permanent_failure_stops(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    updated = queue.fail(entry.id, "Rejected", retryable=False, now=BASE_NOW)
    assert updated.state == FAILED
    assert updated.permanent is True
    assert queue.due(LATER) == []


def test_failures_stop_at_attempt_limit(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    for _ in range(SHARING_MAX_ATTEMPTS):
        entry = queue.fail(entry.id, "Temporary", retryable=True, now=BASE_NOW)
    assert entry.state == FAILED
    assert entry.attempts == SHARING_MAX_ATTEMPTS


def test_cancel_and_retry(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.cancel(entry.id)
    assert queue.get(entry.id).state == CANCELLED
    queue.retry(entry.id)
    reset = queue.get(entry.id)
    assert reset.state == QUEUED
    assert reset.attempts == 0


def test_cancel_blocks_while_uploading(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.claim(entry.id)
    with pytest.raises(ValidationError):
        queue.cancel(entry.id)


def test_cancel_completed_blocked(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.complete(entry.id, "remote-1")
    with pytest.raises(ValidationError):
        queue.cancel(entry.id)


def test_recover_interrupted(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.claim(entry.id)
    assert queue.recover_interrupted() == 1
    recovered = queue.get(entry.id)
    assert recovered.state == QUEUED
    assert queue.recover_interrupted() == 0


def test_stats(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.complete(entry.id, "remote-1")
    queue.enqueue("sample-2", str(sample_file), 2048)
    stats = queue.stats()
    assert stats[COMPLETED] == 1
    assert stats[QUEUED] == 1


def test_clear_finished(queue: UploadQueue, sample_file: Path) -> None:
    entry = queue.enqueue("sample-1", str(sample_file), 2048)
    queue.cancel(entry.id)
    assert queue.clear_finished() == 1
    assert queue.entries() == []
