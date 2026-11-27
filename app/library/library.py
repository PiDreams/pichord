from __future__ import annotations

import hashlib
import shutil
import sqlite3
import uuid
from pathlib import Path

from app.clock import utc_now
from app.config import Paths
from app.library.metadata import read_audio_info
from app.library.models import Sample
from app.library.validation import (
    ValidationError,
    folder_depth,
    sanitize_display_name,
    sanitize_filename,
    sanitize_folder_name,
    validate_sample_file,
)
from app.storage.database import Database

SORT_ORDER = {
    "name": "name COLLATE NOCASE ASC",
    "date": "added_at DESC",
    "size": "size DESC",
    "duration": "duration DESC",
}
HASH_CHUNK = 1024 * 1024


class Library:
    def __init__(self, paths: Paths, database: Database):
        self.paths = paths
        self.database = database

    def list(self, search: str = "", sort: str = "name", folder: str | None = None) -> list[Sample]:
        clauses: list[str] = []
        parameters: list[object] = []
        term = str(search or "").strip()
        if term:
            clauses.append("(name LIKE ? OR filename LIKE ?)")
            wildcard = f"%{term}%"
            parameters.extend([wildcard, wildcard])
        if folder is not None:
            clauses.append("folder = ?")
            parameters.append(folder)
        query = "SELECT * FROM samples"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY " + SORT_ORDER.get(sort, SORT_ORDER["name"])
        with self.database.session() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [Sample.from_row(row) for row in rows]

    def get(self, sample_id: str) -> Sample | None:
        with self.database.session() as connection:
            row = connection.execute("SELECT * FROM samples WHERE id = ?", (sample_id,)).fetchone()
        return Sample.from_row(row) if row else None

    def folders(self) -> list[str]:
        with self.database.session() as connection:
            rows = connection.execute("SELECT DISTINCT folder FROM samples ORDER BY folder").fetchall()
        found = {str(row["folder"]) for row in rows if str(row["folder"])}
        for path in self.paths.samples.rglob("*"):
            if path.is_dir():
                found.add(path.relative_to(self.paths.samples).as_posix())
        return sorted(found)

    def create_folder(self, name: str, parent: str = "") -> str:
        clean = sanitize_folder_name(name)
        folder = f"{parent}/{clean}" if parent else clean
        if folder_depth(folder) > 3:
            raise ValidationError("Folders can be three levels deep.", "folder_depth")
        (self.paths.samples / folder).mkdir(parents=True, exist_ok=True)
        return folder

    def import_file(
        self,
        source: Path,
        folder: str = "",
        name: str | None = None,
        allow_duplicate: bool = False,
    ) -> Sample:
        origin = Path(source)
        size = validate_sample_file(origin)
        info = read_audio_info(origin)
        fingerprint = self.fingerprint(origin)
        if not allow_duplicate:
            existing = self.find_by_fingerprint(fingerprint)
            if existing is not None:
                raise ValidationError(
                    f"Already in the library as {existing.name}.",
                    "duplicate",
                )
        clean_folder = ""
        if folder:
            parts = [sanitize_folder_name(part) for part in str(folder).replace("\\", "/").split("/") if part]
            clean_folder = "/".join(parts)
            if folder_depth(clean_folder) > 3:
                raise ValidationError("Folders can be three levels deep.", "folder_depth")
        target_dir = self.paths.samples / clean_folder if clean_folder else self.paths.samples
        target_dir.mkdir(parents=True, exist_ok=True)
        display = sanitize_display_name(name or origin.stem)
        filename = self.unique_path(target_dir, sanitize_filename(origin.name))
        staging = filename.with_name(filename.name + ".part")
        try:
            shutil.copyfile(origin, staging)
            if staging.stat().st_size != size:
                raise ValidationError("The file could not be copied completely.", "copy_failed")
            staging.replace(filename)
        except OSError as exc:
            staging.unlink(missing_ok=True)
            raise ValidationError(f"The file could not be copied: {exc.strerror or exc}", "copy_failed") from exc
        relative = filename.relative_to(self.paths.samples).as_posix()
        stamp = utc_now()
        sample = Sample(
            id=uuid.uuid4().hex,
            name=display,
            filename=relative,
            format=filename.suffix.lower().lstrip("."),
            size=size,
            duration=info.duration,
            sample_rate=info.sample_rate,
            channels=info.channels,
            folder=clean_folder,
            fingerprint=fingerprint,
            added_at=stamp,
            updated_at=stamp,
        )
        try:
            with self.database.session() as connection:
                connection.execute(
                    """
                    INSERT INTO samples
                    (id, name, filename, format, size, duration, sample_rate, channels, folder, fingerprint, added_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sample.id,
                        sample.name,
                        sample.filename,
                        sample.format,
                        sample.size,
                        sample.duration,
                        sample.sample_rate,
                        sample.channels,
                        sample.folder,
                        sample.fingerprint,
                        sample.added_at,
                        sample.updated_at,
                    ),
                )
        except sqlite3.Error:
            filename.unlink(missing_ok=True)
            raise
        return sample

    def rename(self, sample_id: str, new_name: str) -> Sample:
        sample = self.require(sample_id)
        display = sanitize_display_name(new_name)
        suffix = Path(sample.filename).suffix
        wanted = sanitize_filename(f"{display}{suffix}")
        current = self.paths.samples / sample.filename
        target_dir = current.parent
        target = target_dir / wanted
        if target.exists() and target.resolve() != current.resolve():
            target = self.unique_path(target_dir, wanted)
        if target != current and current.exists():
            current.replace(target)
        relative = target.relative_to(self.paths.samples).as_posix()
        stamp = utc_now()
        with self.database.session() as connection:
            connection.execute(
                "UPDATE samples SET name = ?, filename = ?, updated_at = ? WHERE id = ?",
                (display, relative, stamp, sample_id),
            )
            connection.execute(
                """
                UPDATE upload_queue SET file_path = ?, sample_name = ?, updated_at = ?
                WHERE sample_id = ? AND state IN ('queued', 'uploading')
                """,
                (str(target), display, stamp, sample_id),
            )
        updated = self.get(sample_id)
        if updated is None:
            raise ValidationError("The sample could not be updated.", "missing")
        return updated

    def move(self, sample_id: str, folder: str) -> Sample:
        sample = self.require(sample_id)
        clean_folder = ""
        if folder:
            parts = [sanitize_folder_name(part) for part in str(folder).replace("\\", "/").split("/") if part]
            clean_folder = "/".join(parts)
        source = self.paths.samples / sample.filename
        target_dir = self.paths.samples / clean_folder if clean_folder else self.paths.samples
        target_dir.mkdir(parents=True, exist_ok=True)
        target = self.unique_path(target_dir, source.name)
        if source.exists() and source.resolve() != target.resolve():
            source.replace(target)
        relative = target.relative_to(self.paths.samples).as_posix()
        stamp = utc_now()
        with self.database.session() as connection:
            connection.execute(
                "UPDATE samples SET folder = ?, filename = ?, updated_at = ? WHERE id = ?",
                (clean_folder, relative, stamp, sample_id),
            )
            connection.execute(
                """
                UPDATE upload_queue SET file_path = ?, updated_at = ?
                WHERE sample_id = ? AND state IN ('queued', 'uploading')
                """,
                (str(target), stamp, sample_id),
            )
        updated = self.get(sample_id)
        if updated is None:
            raise ValidationError("The sample could not be moved.", "missing")
        return updated

    def delete(self, sample_id: str, playing: set[str] | None = None) -> None:
        sample = self.require(sample_id)
        if playing and sample_id in playing:
            raise ValidationError("Stop the sample before deleting it.", "playing")
        path = self.paths.samples / sample.filename
        with self.database.session() as connection:
            connection.execute("DELETE FROM samples WHERE id = ?", (sample_id,))
            connection.execute(
                "UPDATE upload_queue SET state = 'cancelled', error = ?, updated_at = ? WHERE sample_id = ? AND state IN ('queued', 'uploading')",
                ("The sample was deleted.", utc_now(), sample_id),
            )
        path.unlink(missing_ok=True)

    def require(self, sample_id: str) -> Sample:
        sample = self.get(sample_id)
        if sample is None:
            raise ValidationError("That sample is not in the library.", "missing")
        return sample

    def find_by_fingerprint(self, fingerprint: str) -> Sample | None:
        with self.database.session() as connection:
            row = connection.execute(
                "SELECT * FROM samples WHERE fingerprint = ? LIMIT 1", (fingerprint,)
            ).fetchone()
        return Sample.from_row(row) if row else None

    def fingerprint(self, path: Path) -> str:
        digest = hashlib.sha256()
        size = 0
        with open(path, "rb") as handle:
            chunk = handle.read(HASH_CHUNK)
            digest.update(chunk)
            size = Path(path).stat().st_size
        digest.update(str(size).encode("ascii"))
        return digest.hexdigest()

    def unique_path(self, folder: Path, filename: str) -> Path:
        candidate = folder / filename
        if not candidate.exists():
            return candidate
        stem = Path(filename).stem
        suffix = Path(filename).suffix
        counter = 2
        while True:
            candidate = folder / f"{stem} {counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def usage(self) -> dict[str, int]:
        total = 0
        count = 0
        for path in self.paths.samples.rglob("*"):
            if path.is_file():
                try:
                    total += path.stat().st_size
                except OSError:
                    continue
                count += 1
        return {"bytes": total, "files": count}
