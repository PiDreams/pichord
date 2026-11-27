from __future__ import annotations

import re
from pathlib import Path

from app.config import MAX_SAMPLE_BYTES, SAMPLE_EXTENSIONS
from app.formatting import format_size

INVALID_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_RESERVED = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}
MAX_STEM_LENGTH = 80


class ValidationError(Exception):
    def __init__(self, message: str, code: str = "invalid"):
        super().__init__(message)
        self.message = message
        self.code = code


def sanitize_filename(name: str, fallback: str = "sample") -> str:
    candidate = str(name or "").replace("\\", "/").split("/")[-1]
    candidate = INVALID_NAME_CHARS.sub("_", candidate).strip(" .")
    suffix = Path(candidate).suffix.lower()
    stem = Path(candidate).stem
    stem = stem.strip(" .") or fallback
    if stem.lower() in WINDOWS_RESERVED:
        stem = f"{stem}_file"
    if len(stem) > MAX_STEM_LENGTH:
        stem = stem[:MAX_STEM_LENGTH].rstrip(" .")
    if suffix and suffix not in SAMPLE_EXTENSIONS:
        suffix = Path(candidate).suffix
    if not suffix:
        suffix = ".wav"
    return f"{stem}{suffix}"


def sanitize_display_name(name: str, fallback: str = "Untitled sample") -> str:
    candidate = INVALID_NAME_CHARS.sub(" ", str(name or "")).strip(" .")
    candidate = re.sub(r"\s+", " ", candidate)
    return candidate[:120] or fallback


def sanitize_folder_name(name: str) -> str:
    candidate = INVALID_NAME_CHARS.sub("_", str(name or "")).strip(" .")
    candidate = candidate.replace("..", "_").strip("._")
    if not candidate or candidate.lower() in WINDOWS_RESERVED:
        raise ValidationError("That folder name cannot be used.", "invalid_folder")
    return candidate[:60]


def validate_sample_file(path: Path) -> int:
    target = Path(path)
    if not target.exists():
        raise ValidationError("That file no longer exists.", "missing")
    if not target.is_file():
        raise ValidationError("That path is not a file.", "not_file")
    if target.suffix.lower() not in SAMPLE_EXTENSIONS:
        allowed = ", ".join(extension.upper().lstrip(".") for extension in SAMPLE_EXTENSIONS)
        raise ValidationError(f"Only {allowed} files can be imported.", "unsupported_format")
    try:
        size = target.stat().st_size
    except OSError as exc:
        raise ValidationError("The file could not be read.", "unreadable") from exc
    if size <= 0:
        raise ValidationError("That file is empty.", "empty")
    if size > MAX_SAMPLE_BYTES:
        raise ValidationError(
            f"Files are limited to {format_size(MAX_SAMPLE_BYTES)}. This one is {format_size(size)}.",
            "too_large",
        )
    return size


def resolve_inside(root: Path, relative: str) -> Path:
    root = Path(root).resolve()
    target = (root / str(relative)).resolve()
    if target != root and root not in target.parents:
        raise ValidationError("That path is outside the PiChord folder.", "path_traversal")
    return target


def folder_depth(folder: str) -> int:
    parts = [part for part in str(folder).replace("\\", "/").split("/") if part]
    return len(parts)
