from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.storage.settings import DEFAULTS, Settings, SettingsError


def test_defaults(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    assert settings.get("master_volume") == pytest.approx(0.8)
    assert settings.get("theme") == "mocha"
    assert settings.get("boot_animation") is True
    assert settings.get("sharing_url") == ""


def test_engine_voice_defaults_to_samples(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    assert settings.get("engine_voice") == "samples"


def test_engine_voice_keeps_a_known_voice(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"engine_voice": "FM Bell"}', encoding="utf-8")
    assert Settings.load(path).get("engine_voice") == "FM Bell"


def test_engine_voice_rejects_unknown_values(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"engine_voice": "Trumpet"}', encoding="utf-8")
    assert Settings.load(path).get("engine_voice") == "samples"


def test_save_and_reload(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    settings = Settings.load(path)
    settings.set("master_volume", 0.42)
    settings.set("theme", "mist")
    settings.set("boot_animation", False)
    settings.set("sharing_url", "https://share.example.com/")
    settings.save()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version"] == 1
    reloaded = Settings.load(path)
    assert reloaded.get("master_volume") == pytest.approx(0.42)
    assert reloaded.get("theme") == "mist"
    assert reloaded.get("boot_animation") is False
    assert reloaded.get("sharing_url") == "https://share.example.com"


def test_volume_is_clamped(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    settings.set("master_volume", 4)
    assert settings.get("master_volume") == pytest.approx(1.0)
    settings.set("master_volume", -2)
    assert settings.get("master_volume") == pytest.approx(0.0)
    settings.set("master_volume", "loud")
    assert settings.get("master_volume") == pytest.approx(0.8)


def test_unknown_theme_falls_back(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"theme": "rainbow"}), encoding="utf-8")
    settings = Settings.load(path)
    assert settings.get("theme") == "mocha"


def test_insecure_url_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"sharing_url": "http://share.example.com"}), encoding="utf-8")
    settings = Settings.load(path)
    assert settings.get("sharing_url") == ""


def test_local_development_url_allowed(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    settings.set("sharing_url", "http://localhost:8000")
    assert settings.get("sharing_url") == "http://localhost:8000"


def test_corrupt_file_falls_back(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("{ this is not json", encoding="utf-8")
    settings = Settings.load(path)
    assert settings.get("master_volume") == pytest.approx(0.8)
    assert (tmp_path / "settings.json.corrupt").exists()


def test_unknown_key_rejected(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    with pytest.raises(SettingsError):
        settings.set("nonsense", 1)


def test_keyboard_map_is_cleaned(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    data = {"keyboard_map": {"C3": "A", "E3": 7, "D3": "shift"}}
    path.write_text(json.dumps(data), encoding="utf-8")
    settings = Settings.load(path)
    assert settings.get("keyboard_map") == {"C3": "a", "E3": "", "D3": ""}


def test_reset(tmp_path: Path) -> None:
    settings = Settings.load(tmp_path / "settings.json")
    settings.set("theme", "midnight")
    settings.reset()
    assert settings.values == Settings(tmp_path / "other.json", DEFAULTS).values
