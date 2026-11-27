from __future__ import annotations

import os
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit

from app.audio.engine import AudioEngine
from app.config import Paths
from app.context import AppContext
from app.input.keymap import PAD_IDS, PAD_KEYS, KeyMap
from app.library.library import Library
from app.sharing.queue import UploadQueue
from app.storage.database import Database
from app.storage.settings import Settings
from app.ui.app_window import MainWindow
from app.ui.widgets import KeyCaptureDialog, SoundPickerDialog
from tests.conftest import write_wav


@pytest.fixture(scope="module")
def application():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def context(tmp_path: Path) -> AppContext:
    paths = Paths.at(tmp_path / "PiChord")
    paths.ensure()
    database = Database(paths.database)
    database.migrate()
    return AppContext(
        paths=paths,
        settings=Settings.load(paths.settings),
        library=Library(paths, database),
        engine=AudioEngine(),
        keymap=KeyMap(database),
        queue=UploadQueue(database),
    )


def test_window_builds_every_screen(application, context: AppContext) -> None:
    window = MainWindow(context)
    for name in window.screens:
        window.open_screen(name)
        window.screens[name].refresh()
    assert window.stack.count() == 6
    assert len(window.home.pads) == 8
    window.close()


def test_keyboard_covers_the_whole_layout() -> None:
    assert set(PAD_KEYS) == set(PAD_IDS)
    assert set(PAD_KEYS.values()) == set("12345678")


def test_keyboard_press_reaches_pad(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.show()
    messages: list[str] = []
    window.home.message.connect(messages.append)
    QTest.keyClick(window.home, Qt.Key_1)
    assert messages
    assert "C3 has no sound" in messages[-1]
    window.close()


def test_keyboard_plays_with_focus_on_another_widget(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.show()
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.volume.setFocus()
    QTest.keyClick(window.home.volume, Qt.Key_5)
    assert messages
    assert "G3 has no sound" in messages[-1]
    window.close()


def test_typing_in_a_text_field_does_not_play_pads(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.show()
    messages: list[str] = []
    window.home.message.connect(messages.append)
    field = QLineEdit(window)
    field.show()
    field.setFocus()
    QTest.keyClick(field, Qt.Key_1)
    assert messages == []
    window.close()


def test_custom_key_mapping_reaches_the_pad(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.show()
    context.settings.set("keyboard_map", {"C3": "a"})
    context.settings.save()
    window.settings.settings_saved.emit()
    messages: list[str] = []
    window.home.message.connect(messages.append)
    QTest.keyClick(window.home, Qt.Key_A)
    assert messages
    assert "C3 has no sound" in messages[-1]
    QTest.keyClick(window.home, Qt.Key_1)
    assert len(messages) == 1
    window.close()


def test_settings_lists_a_key_for_every_pad(application, context: AppContext) -> None:
    window = MainWindow(context)
    assert window.settings.key_buttons["C3"].text() == "C3\n1"
    assert window.settings.key_buttons["C4"].text() == "C4\n8"
    window.close()


def test_key_capture_dialog_reads_a_pressed_key(application) -> None:
    dialog = KeyCaptureDialog("C3")
    dialog.show()
    QTest.keyClick(dialog, Qt.Key_J)
    assert dialog.result() == QDialog.Accepted
    assert dialog.key == "j"
    dialog.close()


def test_key_capture_dialog_can_clear_a_key(application) -> None:
    dialog = KeyCaptureDialog("C3", "a")
    dialog.show()
    QTest.keyClick(dialog, Qt.Key_Backspace)
    assert dialog.key == ""
    dialog.close()


def test_escape_stops_every_sound(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.show()
    window.home.now_playing.setText("C3   ·   pad")
    QTest.keyClick(window.home, Qt.Key_Escape)
    assert window.home.now_playing.text() == "Nothing playing"
    window.close()


def test_clicking_a_pad_selects_and_plays_it(
    application, context: AppContext, tmp_path: Path
) -> None:
    source = write_wav(tmp_path / "source" / "pad.wav")
    sample = context.library.import_file(source)
    context.keymap.assign("C3", sample.id)
    context.engine.available = True
    window = MainWindow(context)
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.pads["C3"].click()
    assert window.home.selected == "C3"
    assert context.engine.voice_count == 1
    assert messages == []
    assert window.home.selection_label.text().startswith("C3")
    assert window.home.now_playing.text().startswith("C3")
    context.engine.stop_all()
    window.close()


def test_loop_button_loops_and_stops_the_selected_pad(
    application, context: AppContext, tmp_path: Path
) -> None:
    source = write_wav(tmp_path / "source" / "pad.wav")
    sample = context.library.import_file(source)
    context.keymap.assign("C3", sample.id)
    context.engine.available = True
    window = MainWindow(context)
    window.home.pads["C3"].click()
    window.home.toggle_loop()
    assert context.engine.looping_keys == {"C3"}
    assert window.home.loop_button.isChecked()
    assert window.home.pads["C3"].property("looping") is True
    window.home.toggle_loop()
    assert context.engine.looping_keys == set()
    assert window.home.loop_button.isChecked() is False
    context.engine.stop_all()
    window.close()


def test_synth_engine_plays_a_pad_without_a_sample(application, context: AppContext) -> None:
    context.settings.set("engine_voice", "FM Piano")
    context.engine.available = True
    window = MainWindow(context)
    window.show()
    window.home.trigger_pad("C3")
    assert context.engine.voice_count == 1
    assert "FM Piano" in window.home.now_playing.text()
    assert window.home.pads["C3"].property("assigned") is True
    context.engine.stop_all()
    window.close()


def test_synth_engine_ignores_missing_samples(application, context: AppContext) -> None:
    context.settings.set("engine_voice", "Sine")
    context.engine.available = True
    window = MainWindow(context)
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.select_pad("G3")
    window.home.toggle_loop()
    assert context.engine.looping_keys == {"G3"}
    assert messages[-1] == "G3 is looping."
    context.engine.stop_all()
    window.close()


def test_sample_engine_still_reports_missing_samples(application, context: AppContext) -> None:
    window = MainWindow(context)
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.trigger_pad("C3")
    assert messages and "no sound" in messages[-1]
    assert context.engine.voice_count == 0
    window.close()


def test_loop_without_a_sound_reports(application, context: AppContext) -> None:
    window = MainWindow(context)
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.select_pad("B3")
    window.home.toggle_loop()
    assert messages
    assert "no sound" in messages[-1]
    assert context.engine.looping_keys == set()
    window.close()


def test_screen_tabs_show_the_selected_page(application, context: AppContext) -> None:
    window = MainWindow(context)
    window.home.select_pad("F3")
    assert window.home.pages.currentIndex() == 0
    window.home.tabs[1].click()
    assert window.home.pages.currentIndex() == 1
    assert window.home.key_info.text().startswith("F3")
    window.home.tabs[2].click()
    assert window.home.pages.currentIndex() == 2
    assert window.home.sound_info.text().startswith("F3")
    window.close()


def test_loop_tracks_page_through_looping_pads(
    application, context: AppContext, tmp_path: Path
) -> None:
    for pad_id, frequency in (("C3", 220), ("D3", 250), ("E3", 330)):
        source = write_wav(tmp_path / pad_id / f"{pad_id}.wav", frequency=frequency)
        sample = context.library.import_file(source)
        context.keymap.assign(pad_id, sample.id)
    context.engine.available = True
    window = MainWindow(context)
    for pad_id in ("C3", "D3", "E3"):
        window.home.select_pad(pad_id)
        window.home.toggle_loop()
    window.home._refresh_live()
    assert window.home.track_state[0].text() == "PLAYING"
    assert "C3" in window.home.track_name[0].text()
    assert window.home.track_state[1].text() == "PLAYING"
    assert "2/2" in window.home.track_page_label.text() or "1/2" in window.home.track_page_label.text()
    window.home.page_tracks(1)
    assert "D3" not in window.home.track_name[0].text()
    assert "E3" in window.home.track_name[0].text()
    assert window.home.track_state[1].text() == "EMPTY"
    window.home.page_tracks(-1)
    assert window.home.track_state[0].text() == "PLAYING"
    assert "C3" in window.home.track_name[0].text()
    context.engine.stop_all()
    window.home._refresh_live()
    assert window.home.track_state[0].text() == "EMPTY"
    window.close()


def test_sound_picker_returns_the_chosen_sample(
    application, context: AppContext, tmp_path: Path
) -> None:
    source = write_wav(tmp_path / "source" / "pad.wav")
    sample = context.library.import_file(source)
    dialog = SoundPickerDialog("C3", context.library.list())
    dialog.list.setCurrentRow(0)
    assert dialog.sample_id() == sample.id
    dialog._clear()
    assert dialog.sample_id() is None
    dialog.close()


def test_assigned_pad_plays_through_engine(application, context: AppContext, tmp_path: Path) -> None:
    source = write_wav(tmp_path / "source" / "pad.wav")
    sample = context.library.import_file(source)
    context.keymap.assign("C3", sample.id)
    context.engine.available = True
    window = MainWindow(context)
    window.home.trigger_pad("C3")
    assert context.engine.voice_count == 1
    context.engine.stop_all()
    window.close()
