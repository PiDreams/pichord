from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass

from app.audio.effects import DEFAULT_STATE
from app.clock import utc_now
from app.storage.database import Database

CATEGORIES = ("Keys", "Pads", "Leads", "Basses", "Bells", "Textures", "User")


@dataclass
class Preset:
    id: str
    name: str
    category: str
    voice: str
    patch: int
    volume: float
    effects: dict[str, float]
    synth: dict[str, float]
    effect_filter: str
    effect_cutoff: float
    factory: bool

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Preset:
        try:
            effects = json.loads(row["effects"])
        except (TypeError, ValueError):
            effects = {}
        if not isinstance(effects, dict):
            effects = {}
        try:
            synth = json.loads(row["synth"])
        except (IndexError, KeyError, TypeError, ValueError):
            synth = {}
        if not isinstance(synth, dict):
            synth = {}
        return cls(
            id=str(row["id"]),
            name=str(row["name"]),
            category=str(row["category"]),
            voice=str(row["voice"]),
            patch=int(row["patch"]),
            volume=float(row["volume"]),
            effects={name: float(value) for name, value in effects.items() if isinstance(value, (int, float))},
            synth={name: float(value) for name, value in synth.items() if isinstance(value, (int, float))},
            effect_filter=str(row["effect_filter"]),
            effect_cutoff=float(row["effect_cutoff"]),
            factory=bool(row["factory"]),
        )


FACTORY_PRESETS = (
    ("Warm Pad", "Pads", "SoundFont", 4, {"reverb": 0.5, "chorus": 0.3}, "lowpass", 3200.0),
    ("Dream Pad", "Pads", "Dream Pad", 0, {"reverb": 0.6, "chorus": 0.4}, "lowpass", 2600.0),
    ("Atmosphere", "Pads", "SoundFont", 10, {"reverb": 0.7, "delay": 0.25}, "off", 2400.0),
    ("Deep Bass", "Basses", "SoundFont", 12, {}, "lowpass", 900.0),
    ("Sub Bass", "Basses", "Sub Bass", 0, {"drive": 0.15}, "lowpass", 700.0),
    ("Saw Lead", "Leads", "SoundFont", 0, {"delay": 0.25, "reverb": 0.2}, "off", 2400.0),
    ("Analog Lead", "Leads", "Unison Saw", 0, {"drive": 0.3, "delay": 0.2}, "lowpass", 4200.0),
    ("Square Keys", "Keys", "Square", 0, {"chorus": 0.25}, "lowpass", 3800.0),
    ("Retro Keys", "Keys", "Tape Keys", 0, {"tremolo": 0.25, "reverb": 0.25}, "off", 2400.0),
    ("Rhodes Stack", "Keys", "SoundFont", 1, {"chorus": 0.3, "reverb": 0.2}, "off", 2400.0),
    ("FM Piano", "Keys", "FM Piano", 0, {"reverb": 0.15}, "off", 2400.0),
    ("Bell", "Bells", "FM Bell", 0, {"reverb": 0.5}, "off", 2400.0),
    ("Glass", "Bells", "Glass Pluck", 0, {"delay": 0.3, "reverb": 0.35}, "off", 2400.0),
    ("Crystal", "Bells", "SoundFont", 9, {"reverb": 0.55}, "off", 2400.0),
    ("Strings", "Textures", "Strings", 0, {"chorus": 0.35, "reverb": 0.45}, "lowpass", 5000.0),
    ("Hybrid Waves", "Textures", "Analog Pad", 0, {"drive": 0.2, "delay": 0.3, "reverb": 0.3}, "highpass", 180.0),
    ("Random Texture", "Textures", "SoundFont", 11, {"delay": 0.4, "reverb": 0.6}, "highpass", 260.0),
)


def capture(settings) -> dict[str, object]:
    return {
        "voice": str(settings.get("engine_voice")),
        "patch": int(settings.get("soundfont_preset") or 0),
        "volume": float(settings.get("master_volume")),
        "effects": dict(settings.get("effects") or DEFAULT_STATE),
        "synth": dict(settings.get("synth") or {}),
        "effect_filter": str(settings.get("effect_filter")),
        "effect_cutoff": float(settings.get("effect_cutoff")),
    }


def apply_to(settings, preset: Preset) -> None:
    settings.set("engine_voice", preset.voice)
    settings.set("soundfont_preset", preset.patch)
    settings.set("master_volume", preset.volume)
    settings.set("effects", preset.effects)
    settings.set("synth", preset.synth)
    settings.set("effect_filter", preset.effect_filter)
    settings.set("effect_cutoff", preset.effect_cutoff)


class PresetStore:
    def __init__(self, database: Database):
        self.database = database

    def seed(self) -> int:
        with self.database.session() as connection:
            count = int(connection.execute("SELECT COUNT(*) FROM presets").fetchone()[0])
            if count:
                return 0
            stamp = utc_now()
            rows = [
                (
                    uuid.uuid4().hex,
                    name,
                    category,
                    voice,
                    patch,
                    0.8,
                    json.dumps(effects),
                    kind,
                    cutoff,
                    1,
                    stamp,
                )
                for name, category, voice, patch, effects, kind, cutoff in FACTORY_PRESETS
            ]
            connection.executemany(
                "INSERT INTO presets (id, name, category, voice, patch, volume, effects, "
                "effect_filter, effect_cutoff, factory, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
            return len(rows)

    def list(self, search: str = "", category: str = "") -> list[Preset]:
        query = "SELECT * FROM presets"
        clauses: list[str] = []
        parameters: list[object] = []
        term = str(search or "").strip()
        if term:
            clauses.append("(name LIKE ? OR category LIKE ?)")
            wildcard = f"%{term}%"
            parameters.extend([wildcard, wildcard])
        if category:
            clauses.append("category = ?")
            parameters.append(category)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY factory DESC, category COLLATE NOCASE, name COLLATE NOCASE"
        with self.database.session() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [Preset.from_row(row) for row in rows]

    def get(self, preset_id: str) -> Preset | None:
        with self.database.session() as connection:
            row = connection.execute("SELECT * FROM presets WHERE id = ?", (preset_id,)).fetchone()
        return Preset.from_row(row) if row else None

    def create(
        self,
        name: str,
        values: dict[str, object],
        category: str = "User",
        factory: bool = False,
    ) -> Preset:
        preset_id = uuid.uuid4().hex
        clean_name = str(name).strip()[:64] or "Untitled"
        clean_category = category if category in CATEGORIES else "User"
        with self.database.session() as connection:
            connection.execute(
                "INSERT INTO presets (id, name, category, voice, patch, volume, effects, synth, "
                "effect_filter, effect_cutoff, factory, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    preset_id,
                    clean_name,
                    clean_category,
                    str(values["voice"]),
                    int(values["patch"]),
                    float(values["volume"]),
                    json.dumps(dict(values["effects"])),
                    json.dumps(dict(values.get("synth") or {})),
                    str(values["effect_filter"]),
                    float(values["effect_cutoff"]),
                    1 if factory else 0,
                    utc_now(),
                ),
            )
        created = self.get(preset_id)
        if created is None:
            raise ValueError("The preset could not be saved.")
        return created

    def rename(self, preset_id: str, name: str) -> bool:
        clean = str(name).strip()[:64]
        if not clean:
            return False
        with self.database.session() as connection:
            cursor = connection.execute(
                "UPDATE presets SET name = ?, factory = 0, updated_at = ? WHERE id = ?",
                (clean, utc_now(), preset_id),
            )
            return cursor.rowcount > 0

    def duplicate(self, preset_id: str, name: str | None = None) -> Preset | None:
        original = self.get(preset_id)
        if original is None:
            return None
        values = {
            "voice": original.voice,
            "patch": original.patch,
            "volume": original.volume,
            "effects": original.effects,
            "synth": original.synth,
            "effect_filter": original.effect_filter,
            "effect_cutoff": original.effect_cutoff,
        }
        return self.create(name or f"{original.name} copy", values, category=original.category)

    def delete(self, preset_id: str) -> bool:
        with self.database.session() as connection:
            cursor = connection.execute("DELETE FROM presets WHERE id = ?", (preset_id,))
            return cursor.rowcount > 0
