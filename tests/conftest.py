from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Paths
from app.library.library import Library
from app.storage.database import Database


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


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "source" / "kick.wav")
