from __future__ import annotations

import math
import os
import struct
import wave
from pathlib import Path

import pytest

from app.audio.engine import AudioEngine
from app.config import Paths
from app.context import AppContext
from app.input.keymap import KeyMap
from app.library.library import Library
from app.sharing.queue import UploadQueue
from app.storage.database import Database
from app.storage.settings import Settings


def write_wav(
    path: Path,
    seconds: float = 0.5,
    rate: int = 44100,
    channels: int = 1,
    frequency: float = 440.0,
) -> Path:
    frames = int(rate * seconds)
    payload = bytearray()
    for index in range(frames):
        value = int(32767 * 0.2 * math.sin(2 * math.pi * frequency * index / rate))
        for _ in range(channels):
            payload += struct.pack("<h", value)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(bytes(payload))
    return path


@pytest.fixture
def paths(tmp_path: Path) -> Paths:
    root = Paths.at(tmp_path / "PiChord")
    root.ensure()
    return root


@pytest.fixture
def database(paths: Paths) -> Database:
    database = Database(paths.database)
    database.migrate()
    return database


@pytest.fixture
def library(paths: Paths, database: Database) -> Library:
    return Library(paths, database)


@pytest.fixture(scope="session")
def application():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def context(paths: Paths, database: Database) -> AppContext:
    return AppContext(
        paths=paths,
        settings=Settings.load(paths.settings),
        library=Library(paths, database),
        engine=AudioEngine(),
        keymap=KeyMap(database),
        queue=UploadQueue(database),
    )


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "source" / "kick.wav")
