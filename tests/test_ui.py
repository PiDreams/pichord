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
from app.ui.widgets import KeyCaptureDialog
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
    assert window.stack.count() == 5
    assert len(window.home.pads) == 16
    window.close()


def test_keyboard_covers_the_whole_layout() -> None:
    assert set(PAD_KEYS) == set(PAD_IDS)
    assert set(PAD_KEYS.values()) == set("12345678qwertyui")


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
    QTest.keyClick(window.home.volume, Qt.Key_Q)
    assert messages
    assert "G#3 has no sound" in messages[-1]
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
    assert window.settings.key_buttons["D#4"].text() == "D#4\nI"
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


def test_clicking_pad_without_assignment_reports(application, context: AppContext) -> None:
    window = MainWindow(context)
    messages: list[str] = []
    window.home.message.connect(messages.append)
    window.home.pads["C3"].click()
    assert messages
    assert "no sound" in messages[0]
    window.close()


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
