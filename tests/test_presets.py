from __future__ import annotations

from app.context import AppContext
from app.library.presets import FACTORY_PRESETS, PresetStore, apply_to, capture
from app.storage.database import Database
from app.storage.settings import Settings
from app.ui.app_window import MainWindow


def test_factory_presets_are_seeded_once(database: Database) -> None:
    store = PresetStore(database)
    assert store.seed() == len(FACTORY_PRESETS)
    assert store.seed() == 0
    names = [preset.name for preset in store.list()]
    assert "Warm Pad" in names
    assert "Deep Bass" in names
    assert len(names) == len(FACTORY_PRESETS)


def test_preset_list_is_searchable(database: Database) -> None:
    store = PresetStore(database)
    store.seed()
    assert [preset.name for preset in store.list("glass")] == ["Glass"]
    assert len(store.list("Bells")) == 3
    assert store.list("nothing here") == []


def test_save_rename_duplicate_and_delete(database: Database) -> None:
    store = PresetStore(database)
    store.seed()
    source = store.list("Saw Lead")[0]
    copy = store.duplicate(source.id)
    assert copy is not None
    assert copy.name == "Saw Lead copy"
    assert copy.voice == source.voice
    assert copy.effects == source.effects

    assert store.rename(copy.id, "Mono Lead") is True
    assert store.get(copy.id).name == "Mono Lead"
    assert store.get(copy.id).factory is False

    assert store.delete(copy.id) is True
    assert store.get(copy.id) is None
    assert store.delete("missing") is False


def test_capture_and_apply_round_trip(tmp_path) -> None:
    settings = Settings(tmp_path / "settings.json")
    settings.update(
        engine_voice="SoundFont",
        soundfont_preset=3,
        master_volume=0.55,
        effects={"reverb": 0.4, "delay": 0.2},
        effect_filter="highpass",
        effect_cutoff=320.0,
    )
    values = capture(settings)
    other = Settings(tmp_path / "other.json")
    store = PresetStore(Database(tmp_path / "db.sqlite"))
    store.database.migrate()
    preset = store.create("Test", values)
    apply_to(other, preset)
    assert other.get("engine_voice") == "SoundFont"
    assert other.get("soundfont_preset") == 3
    assert other.get("master_volume") == 0.55
    assert other.get("effects")["reverb"] == 0.4
    assert other.get("effect_filter") == "highpass"
    assert other.get("effect_cutoff") == 320.0


def test_synth_settings_are_stored_in_presets(tmp_path) -> None:
    settings = Settings(tmp_path / "settings.json")
    settings.update(engine_voice="Saw", synth={"attack": 0.42, "cutoff": 640.0, "detune": 12.0})
    store = PresetStore(Database(tmp_path / "db.sqlite"))
    store.database.migrate()
    preset = store.create("Custom", capture(settings))
    stored = store.get(preset.id)
    assert stored is not None
    assert stored.synth["attack"] == 0.42
    assert stored.synth["cutoff"] == 640.0

    other = Settings(tmp_path / "other.json")
    apply_to(other, stored)
    assert other.get("synth")["detune"] == 12.0


def test_sounds_screen_lists_and_loads(application, context: AppContext) -> None:
    context.presets = PresetStore(context.library.database)
    context.presets.seed()
    window = MainWindow(context)
    window.show()
    window.open_screen("sounds")
    assert window.sounds.list.count() == len(FACTORY_PRESETS)

    window.sounds.list.setCurrentRow(0)
    window.sounds.load()
    first = context.presets.list()[0]
    assert context.settings.get("engine_voice") == first.voice
    assert context.settings.get("soundfont_preset") == first.patch
    assert context.engine._synth_params == context.settings.get("synth")
    window.close()


def test_sounds_screen_saves_the_current_sound(application, context: AppContext, monkeypatch) -> None:
    context.presets = PresetStore(context.library.database)
    context.settings.set("engine_voice", "Square")
    context.settings.set("effects", {"reverb": 0.7})
    window = MainWindow(context)
    window.show()
    monkeypatch.setattr("app.ui.screens.sounds.text_prompt", lambda *_args, **_kwargs: "My patch")
    window.sounds.save_current()
    saved = context.presets.list("My patch")
    assert len(saved) == 1
    assert saved[0].voice == "Square"
    assert saved[0].effects["reverb"] == 0.7
    window.close()
