from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QLineEdit,
    QPlainTextEdit,
    QTextEdit,
    QWidget,
)

from app.input.hotkeys import bindings

TEXT_INPUTS = (QLineEdit, QPlainTextEdit, QTextEdit, QAbstractSpinBox, QComboBox)


class PadKeyboard(QObject):
    pad_pressed = Signal(str)
    stop_requested = Signal()

    def __init__(self, window: QWidget, mapping: dict[str, str] | None = None, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.keys: dict[str, str] = {}
        self.set_mapping(mapping if mapping is not None else bindings(None))
        self.application = QApplication.instance()
        if self.application is not None:
            self.application.installEventFilter(self)

    def set_mapping(self, mapping: dict[str, str]) -> None:
        self.keys = {key: pad_id for pad_id, key in mapping.items() if key}

    def eventFilter(self, watched, event) -> bool:
        if event.type() != QEvent.KeyPress or event.isAutoRepeat():
            return False
        if not self._in_window(watched):
            return False
        if event.key() == Qt.Key_Escape:
            self.stop_requested.emit()
            return True
        if event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return False
        if self._is_text_input(watched):
            return False
        key_id = self.keys.get(event.text().lower())
        if key_id is None:
            return False
        self.pad_pressed.emit(key_id)
        return True

    def _is_text_input(self, watched) -> bool:
        if isinstance(watched, TEXT_INPUTS):
            return True
        if self.application is None:
            return False
        return isinstance(self.application.focusWidget(), TEXT_INPUTS)

    def _in_window(self, watched) -> bool:
        if not isinstance(watched, QWidget):
            return False
        return watched is self.window or self.window.isAncestorOf(watched)
