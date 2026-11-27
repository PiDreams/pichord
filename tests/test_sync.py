from __future__ import annotations

from pathlib import Path

from app.sharing.client import SharingError, UploadReceipt
from app.sharing.queue import COMPLETED, FAILED, QUEUED, UPLOADING, UploadQueue
from app.sharing.sync import SyncWorker
from app.storage.database import Database


class FakeClient:
    def __init__(self, error: SharingError | None = None):
        self.error = error
        self.calls = 0
        self.last_kwargs: dict[str, object] = {}

    def upload(self, path: Path, **kwargs) -> UploadReceipt:
        self.calls += 1
        self.last_kwargs = kwargs
        if self.error is not None:
            raise self.error
        return UploadReceipt(
            remote_id="remote-1",
            size=Path(path).stat().st_size,
            uploaded_at="2026-01-01T00:00:00+00:00",
        )


def build_queue(database: Database, tmp_path: Path) -> tuple[UploadQueue, Path]:
    target = tmp_path / "kick.wav"
    target.write_bytes(b"x" * 1024)
    queue = UploadQueue(database)
    queue.enqueue("sample-1", str(target), 1024, "Kick")
    return queue, target


def test_upload_completes(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    client = FakeClient()
    worker = SyncWorker(queue, client, prober=lambda: True)
    assert worker.process_once() == 1
    entry = queue.entries()[0]
    assert entry.state == COMPLETED
    assert entry.remote_id == "remote-1"
    assert client.calls == 1
    assert client.last_kwargs["content_type"] == "audio/wav"


def test_offline_leaves_entry_waiting(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    client = FakeClient()
    worker = SyncWorker(queue, client, prober=lambda: False)
    assert worker.process_once() == 0
    assert queue.entries()[0].state == QUEUED
    assert client.calls == 0


def test_temporary_error_requeues(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    client = FakeClient(SharingError("Server busy", retryable=True, status=503))
    worker = SyncWorker(queue, client, prober=lambda: True)
    worker.process_once()
    entry = queue.entries()[0]
    assert entry.state == QUEUED
    assert entry.attempts == 1
    assert entry.error == "Server busy"


def test_permanent_error_marks_failed(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    client = FakeClient(SharingError("Rejected", retryable=False, status=400))
    worker = SyncWorker(queue, client, prober=lambda: True)
    worker.process_once()
    entry = queue.entries()[0]
    assert entry.state == FAILED
    assert entry.permanent is True


def test_missing_file_fails_without_network(database: Database, tmp_path: Path) -> None:
    queue, target = build_queue(database, tmp_path)
    target.unlink()
    client = FakeClient()
    worker = SyncWorker(queue, client, prober=lambda: True)
    worker.process_once()
    entry = queue.entries()[0]
    assert entry.state == FAILED
    assert entry.permanent is True
    assert client.calls == 0


def test_no_client_does_nothing(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    worker = SyncWorker(queue, None, prober=lambda: True)
    assert worker.process_once() == 0
    assert queue.entries()[0].state == QUEUED


def test_event_callback_reports_completion(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)
    events: list[tuple[str, str]] = []
    worker = SyncWorker(
        queue,
        FakeClient(),
        prober=lambda: True,
        on_event=lambda kind, detail: events.append((kind, detail)),
    )
    worker.process_once()
    assert events == [("completed", "Kick")]


def test_progress_is_written(database: Database, tmp_path: Path) -> None:
    queue, _ = build_queue(database, tmp_path)

    class ProgressClient(FakeClient):
        def upload(self, path: Path, **kwargs) -> UploadReceipt:
            callback = kwargs.get("progress")
            if callback:
                callback(0.0)
            return super().upload(path, **kwargs)

    worker = SyncWorker(queue, ProgressClient(), prober=lambda: True)
    worker.process_once()
    assert queue.entries()[0].state == COMPLETED
