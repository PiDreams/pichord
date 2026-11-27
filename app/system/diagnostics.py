from __future__ import annotations

import json
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.config import VERSION, Paths


def audio_snapshot(engine) -> dict[str, object]:
    if engine is None:
        return {"available": False, "error": "Audio engine not started"}
    return {
        "available": bool(getattr(engine, "available", False)),
        "device": str(getattr(engine, "device_name", "") or ""),
        "sample_rate": int(getattr(engine, "sample_rate", 0) or 0),
        "error": str(getattr(engine, "last_error", "") or ""),
    }


def storage_snapshot(paths: Paths) -> dict[str, object]:
    total = 0
    files = 0
    if paths.samples.exists():
        for item in paths.samples.rglob("*"):
            if item.is_file():
                try:
                    total += item.stat().st_size
                except OSError:
                    continue
                files += 1
    try:
        usage = shutil.disk_usage(str(paths.root))
        free = int(usage.free)
    except OSError:
        free = 0
    return {
        "root": str(paths.root),
        "sample_bytes": total,
        "sample_files": files,
        "free_bytes": free,
    }


def collect(paths: Paths, engine=None, online: bool | None = None) -> dict[str, object]:
    return {
        "app": "PiChord",
        "version": VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "audio": audio_snapshot(engine),
        "storage": storage_snapshot(paths),
        "online": online,
    }


def write_report(paths: Paths, report: dict[str, object]) -> Path:
    paths.logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = paths.logs / f"diagnostics-{stamp}.json"
    target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target
