from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "PiChord"
APP_SLUG = "pichord"
ORG_NAME = "PiDream Studios"
VERSION = "0.1.0"

MAX_SAMPLE_BYTES = 100 * 1024 * 1024
SAMPLE_EXTENSIONS = (".wav", ".mp3")
DEFAULT_SAMPLE_RATE = 44100
AUDIO_BLOCK_SIZE = 512
MAX_FOLDERS_DEPTH = 3

SHARING_API_TIMEOUT = 60.0
SHARING_POLL_SECONDS = 20.0
SHARING_MAX_ATTEMPTS = 6


@dataclass(frozen=True)
class Paths:
    root: Path
    samples: Path
    recordings: Path
    exports: Path
    imports: Path
    cache: Path
    logs: Path
    database: Path
    settings: Path

    @classmethod
    def default(cls) -> "Paths":
        override = os.environ.get("PICHORD_HOME")
        if override:
            root = Path(override).expanduser()
        elif sys.platform == "win32":
            root = Path.home() / "PiChord"
        else:
            root = Path.home() / "PiChord"
        return cls.at(root.absolute())

    @classmethod
    def at(cls, root: Path) -> "Paths":
        root = Path(root)
        return cls(
            root=root,
            samples=root / "samples",
            recordings=root / "recordings",
            exports=root / "exports",
            imports=root / "imports",
            cache=root / "cache",
            logs=root / "logs",
            database=root / "pichord.db",
            settings=root / "settings.json",
        )

    def ensure(self) -> None:
        for folder in (
            self.root,
            self.samples,
            self.recordings,
            self.exports,
            self.imports,
            self.cache,
            self.logs,
        ):
            folder.mkdir(parents=True, exist_ok=True)
