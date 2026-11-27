from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from app.config import SHARING_POLL_SECONDS
from app.sharing.client import SharingClient, SharingError
from app.sharing.net import is_online
from app.sharing.queue import UploadQueue

EventCallback = Callable[[str, str], None]


class SyncWorker:
    def __init__(
        self,
        queue: UploadQueue,
        client: SharingClient | None,
        prober: Callable[[], bool] | None = None,
        interval: float = SHARING_POLL_SECONDS,
        on_event: EventCallback | None = None,
    ):
        self.queue = queue
        self.client = client
        self.prober = prober or is_online
        self.interval = max(1.0, float(interval))
        self.on_event = on_event
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_error = ""

    def online(self) -> bool:
        try:
            return bool(self.prober())
        except Exception:
            return False

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="pichord-sync", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=3.0)
        self._thread = None

    def _emit(self, kind: str, detail: str) -> None:
        if self.on_event is not None:
            try:
                self.on_event(kind, detail)
            except Exception:
                pass

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            self.process_once()

    def process_once(self, now: str | None = None) -> int:
        if self.client is None:
            return 0
        if not self.online():
            self.last_error = "Waiting for a network connection."
            return 0
        completed = 0
        for entry in self.queue.due(now):
            if self._stop.is_set():
                break
            path = Path(entry.file_path)
            if not path.exists():
                self.queue.fail(entry.id, "The sample file is no longer available.", retryable=False)
                self._emit("failed", entry.sample_name or path.name)
                continue
            if not self.queue.claim(entry.id):
                continue
            content_type = "audio/mpeg" if path.suffix.lower() == ".mp3" else "audio/wav"
            try:
                receipt = self.client.upload(
                    path,
                    content_type=content_type,
                    sample_id=entry.sample_id or "",
                    sample_name=entry.sample_name or path.stem,
                    duration=0.0,
                    idempotency_key=entry.idempotency_key,
                    progress=lambda value, identifier=entry.id: self.queue.set_progress(identifier, value),
                )
            except SharingError as exc:
                self.queue.fail(entry.id, exc.message, retryable=exc.retryable)
                self.last_error = exc.message
                self._emit("failed", entry.sample_name or path.name)
            except Exception as exc:
                self.queue.fail(entry.id, "The upload failed unexpectedly.", retryable=True)
                self.last_error = str(exc)
                self._emit("failed", entry.sample_name or path.name)
            else:
                self.queue.complete(entry.id, receipt.remote_id)
                completed += 1
                self.last_error = ""
                self._emit("completed", entry.sample_name or path.name)
        return completed
