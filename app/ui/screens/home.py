from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.audio.engine import AudioError
from app.context import AppContext
from app.input.hotkeys import bindings as keyboard_bindings
from app.input.keymap import PAD_ROWS
from app.ui.widgets import Panel, ScreenHeader, button, label, truncate


class PadButton(QPushButton):
    def __init__(self, key_id: str, parent=None):
        super().__init__(key_id, parent)
        self.key_id = key_id
        self.setObjectName("Pad")
        self.setMinimumSize(94, 82)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("assigned", False)

    def show_assignment(self, sample_name: str | None, shortcut: str = "") -> None:
        self.setProperty("assigned", sample_name is not None)
        key_hint = f"Computer key: {shortcut.upper()}" if shortcut else "No computer key"
        if sample_name:
            self.setText(f"{self.key_id}\n{truncate(sample_name, 16)}")
            self.setToolTip(f"{sample_name}\n{key_hint}")
        else:
            self.setText(self.key_id)
            self.setToolTip(f"No sound assigned\n{key_hint}")
        self.style().unpolish(self)
        self.style().polish(self)


class HomeScreen(QWidget):
    message = Signal(str)
    navigate_requested = Signal(str)

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context
        self.pads: dict[str, PadButton] = {}
        self.bindings = keyboard_bindings(context.settings.get("keyboard_map"))
        self.setFocusPolicy(Qt.StrongFocus)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        header_row = QHBoxLayout()
        header_row.addWidget(ScreenHeader("PiChord", "PiDream Studios"))
        header_row.addStretch(1)
        self.audio_badge = label("Audio starting", "Badge")
        header_row.addWidget(self.audio_badge, alignment=Qt.AlignTop)
        layout.addLayout(header_row)

        self.notice = label("", "Warn")
        self.notice.hide()
        layout.addWidget(self.notice)

        board = Panel()
        grid = QGridLayout(board)
        grid.setContentsMargins(16, 16, 16, 16)
        grid.setSpacing(10)
        for row_index, row in enumerate(PAD_ROWS):
            for column_index, key_id in enumerate(row):
                pad = PadButton(key_id)
                pad.pressed.connect(lambda identifier=key_id: self.trigger_pad(identifier))
                grid.addWidget(pad, row_index, column_index)
                self.pads[key_id] = pad
        layout.addWidget(board, 1)
        layout.addWidget(
            label(
                "Computer keys play the pads on every screen and can be changed in Settings. Esc stops all.",
                "Subtle",
            )
        )

        footer = Panel()
        footer_row = QHBoxLayout(footer)
        footer_row.setContentsMargins(18, 14, 18, 14)
        footer_row.setSpacing(14)
        self.now_playing = label("Nothing playing", "Value")
        footer_row.addWidget(self.now_playing, 1)
        stop = button("Stop all")
        stop.clicked.connect(self.stop_all)
        footer_row.addWidget(stop)
        manage = button("Manage sounds")
        manage.clicked.connect(lambda: self.navigate_requested.emit("library"))
        footer_row.addWidget(manage)
        footer_row.addWidget(label("Volume", "Subtle"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(150)
        self.volume.valueChanged.connect(self.volume_changed)
        footer_row.addWidget(self.volume)
        layout.addWidget(footer)

    def trigger_pad(self, key_id: str) -> None:
        assignment = self.context.keymap.load().get(key_id)
        if assignment is None or not assignment.sample_id:
            self.message.emit(f"{key_id} has no sound yet. Assign one from the library.")
            return
        sample = self.context.library.get(assignment.sample_id)
        if sample is None:
            self.message.emit(f"The sound on {key_id} is missing from the library.")
            return
        try:
            self.context.engine.trigger(key_id, sample.path(self.context.paths), assignment.volume)
        except AudioError as exc:
            self.message.emit(exc.message)
            return
        self.now_playing.setText(f"{key_id}   ·   {sample.name}")

    def stop_all(self) -> None:
        self.context.engine.stop_all()
        self.now_playing.setText("Nothing playing")

    def volume_changed(self, value: int) -> None:
        level = value / 100.0
        self.context.engine.set_master_volume(level)
        self.context.settings.set("master_volume", level)

    def refresh(self) -> None:
        assignments = self.context.keymap.load()
        self.bindings = keyboard_bindings(self.context.settings.get("keyboard_map"))
        for key_id, pad in self.pads.items():
            assignment = assignments[key_id]
            name = None
            if assignment.sample_id:
                sample = self.context.library.get(assignment.sample_id)
                name = sample.name if sample is not None else "Missing sample"
            pad.show_assignment(name, self.bindings.get(key_id, ""))
        self.volume.blockSignals(True)
        self.volume.setValue(int(round(float(self.context.settings.get("master_volume")) * 100)))
        self.volume.blockSignals(False)
        engine = self.context.engine
        engine_error = engine.last_error or "No audio output device was found."
        if engine.available:
            self.audio_badge.setText(f"Audio ready · {engine.sample_rate} Hz")
            self.notice.hide()
        else:
            self.audio_badge.setText("Audio unavailable")
            self.notice.setText(engine_error)
            self.notice.show()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
        self.setFocus()
