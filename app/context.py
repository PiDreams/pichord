from __future__ import annotations

import shutil
from dataclasses import dataclass, field

from app.audio.engine import AudioEngine
from app.config import Paths
from app.input.keymap import KeyMap
from app.library.library import Library
from app.library.presets import PresetStore
from app.sharing.client import SharingClient
from app.sharing.net import is_online
from app.sharing.queue import UploadQueue
from app.sharing.sync import SyncWorker
from app.storage.settings import Settings
from app.system.diagnostics import collect


@dataclass
class AppContext:
    paths: Paths
    settings: Settings
    library: Library
    engine: AudioEngine
    keymap: KeyMap
    queue: UploadQueue
    presets: PresetStore | None = None
    sync: SyncWorker | None = None
    client: SharingClient | None = None
    notices: list[str] = field(default_factory=list)

    def storage_summary(self) -> dict[str, int]:
        usage = shutil.disk_usage(str(self.paths.root))
        library = self.library.usage()
        return {
            "library_bytes": library["bytes"],
            "library_files": library["files"],
            "free_bytes": int(usage.free),
        }

    def online(self) -> bool:
        return is_online()

    def configure_sharing(self, url: str, token: str = "") -> SharingClient | None:
        if self.sync is not None:
            self.sync.stop()
            self.sync = None
        if not url:
            self.client = None
            return None
        self.client = SharingClient(url, token)
        self.sync = SyncWorker(self.queue, self.client)
        return self.client

    def start_sync(self) -> bool:
        if self.sync is None:
            return False
        self.queue.recover_interrupted()
        self.sync.start()
        return True

    def stop_sync(self) -> None:
        if self.sync is not None:
            self.sync.stop()

    def diagnostics(self) -> dict[str, object]:
        return collect(self.paths, self.engine, online=None)
