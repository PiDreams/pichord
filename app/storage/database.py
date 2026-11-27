from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 5

MIGRATIONS = (
    """
    CREATE TABLE IF NOT EXISTS samples (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        filename TEXT NOT NULL UNIQUE,
        format TEXT NOT NULL,
        size INTEGER NOT NULL,
        duration REAL NOT NULL,
        sample_rate INTEGER NOT NULL,
        channels INTEGER NOT NULL,
        folder TEXT NOT NULL DEFAULT '',
        fingerprint TEXT NOT NULL,
        added_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_samples_name ON samples(name);
    CREATE INDEX IF NOT EXISTS idx_samples_folder ON samples(folder);
    CREATE INDEX IF NOT EXISTS idx_samples_fingerprint ON samples(fingerprint);
    """,
    """
    CREATE TABLE IF NOT EXISTS key_mappings (
        key_id TEXT PRIMARY KEY,
        sample_id TEXT,
        volume REAL NOT NULL DEFAULT 1.0,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (sample_id) REFERENCES samples(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS upload_queue (
        id TEXT PRIMARY KEY,
        sample_id TEXT,
        sample_name TEXT NOT NULL DEFAULT '',
        file_path TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        state TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        progress REAL NOT NULL DEFAULT 0,
        remote_id TEXT,
        error TEXT,
        permanent INTEGER NOT NULL DEFAULT 0,
        idempotency_key TEXT NOT NULL UNIQUE,
        next_attempt_at TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_queue_state ON upload_queue(state, next_attempt_at);
    """,
    """
    CREATE TABLE IF NOT EXISTS presets (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'User',
        voice TEXT NOT NULL,
        patch INTEGER NOT NULL DEFAULT 0,
        volume REAL NOT NULL DEFAULT 0.8,
        effects TEXT NOT NULL DEFAULT '{}',
        effect_filter TEXT NOT NULL DEFAULT 'off',
        effect_cutoff REAL NOT NULL DEFAULT 2400,
        factory INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_presets_name ON presets(name);
    """,
    """
    ALTER TABLE presets ADD COLUMN synth TEXT NOT NULL DEFAULT '{}';
    """,
)


class Database:
    def __init__(self, path: Path):
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=15.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def migrate(self) -> int:
        with self.session() as connection:
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            while version < len(MIGRATIONS):
                script = MIGRATIONS[version]
                connection.executescript(script)
                version += 1
                connection.execute(f"PRAGMA user_version = {version}")
            return version

    def schema_version(self) -> int:
        with self.session() as connection:
            return int(connection.execute("PRAGMA user_version").fetchone()[0])
