from __future__ import annotations

from app.audio import soundfont, synth
from app.audio.patches import all_patches, find_patch, step_patch
from app.context import AppContext
from app.ui.app_window import MainWindow


def test_patch_list_covers_both_engines() -> None:
    items = all_patches()
    assert len(items) == len(synth.VOICES) + len(soundfont.INSTRUMENTS)
    voices = {voice for voice, _preset, _name in items}
    assert {"Saw", "Square", "Sub Bass", "SoundFont"} <= voices


def test_step_wraps_both_ways() -> None:
    items = all_patches()
    last_voice, last_preset, _name = items[-1]
    first_voice, first_preset, _name = items[0]
    assert step_patch(last_voice, last_preset, 1) == items[0]
    assert step_patch(first_voice, first_preset, -1) == items[-1]


def test_find_patch_falls_back_to_the_start() -> None:
    assert find_patch("SoundFont", 13) == len(synth.VOICES) + 13
    assert find_patch("Sample pads", 0) == 0
    assert find_patch("Nonsense", 4) == 0


def test_home_patch_button_moves_to_the_next_synth(application, context: AppContext) -> None:
    context.settings.set("engine_voice", "SoundFont")
    context.settings.set("soundfont_preset", 0)
    context.engine.available = True
    window = MainWindow(context)
    window.show()
    window.home.change_patch(1)
    assert context.settings.get("engine_voice") == "SoundFont"
    assert context.settings.get("soundfont_preset") == 1
    assert window.home.patch_label.text() == "SQUARE LEAD"
    context.engine.stop_all()
    window.close()


def test_home_patch_button_wraps_into_the_native_synth(application, context: AppContext) -> None:
    context.settings.set("engine_voice", "SoundFont")
    context.settings.set("soundfont_preset", len(soundfont.INSTRUMENTS) - 1)
    context.engine.available = True
    window = MainWindow(context)
    window.show()
    window.home.change_patch(1)
    assert context.settings.get("engine_voice") == synth.VOICES[0]
    assert window.home.patch_label.text() == synth.VOICES[0].upper()
    context.engine.stop_all()
    window.close()
