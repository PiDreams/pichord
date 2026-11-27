from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from app.config import Paths


@dataclass(frozen=True)
class Sample:
    id: str
    name: str
    filename: str
    format: str
    size: int
    duration: float
    sample_rate: int
    channels: int
    folder: str
    fingerprint: str
    added_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Sample":
        return cls(
            id=str(row["id"]),
            name=str(row["name"]),
            filename=str(row["filename"]),
            format=str(row["format"]),
            size=int(row["size"]),
            duration=float(row["duration"]),
            sample_rate=int(row["sample_rate"]),
            channels=int(row["channels"]),
            folder=str(row["folder"]),
            fingerprint=str(row["fingerprint"]),
            added_at=str(row["added_at"]),
            updated_at=str(row["updated_at"]),
        )

    def path(self, paths: Paths) -> Path:
        return paths.samples / Path(self.filename)
