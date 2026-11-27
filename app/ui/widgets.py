from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.library.models import Sample


def truncate(text: str, limit: int = 18) -> str:
    value = str(text or "").strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def button(text: str, primary: bool = False, danger: bool = False, parent=None) -> QPushButton:
    widget = QPushButton(text, parent)
    if primary:
        widget.setObjectName("Primary")
    elif danger:
        widget.setObjectName("Danger")
    widget.setCursor(Qt.PointingHandCursor)
    return widget


def label(text: str, role: str = "", parent=None) -> QLabel:
    widget = QLabel(text, parent)
    if role:
        widget.setObjectName(role)
    return widget


class Panel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Panel")


class ScreenHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(label(title, "Title"))
        if subtitle:
            layout.addWidget(label(subtitle, "Subtle"))


class NavButton(QPushButton):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("Nav")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(44)


class EmptyState(QWidget):
    def __init__(self, message: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 24, 18, 24)
        layout.addWidget(label(message, "Subtle"), alignment=Qt.AlignCenter)


class TextPromptDialog(QDialog):
    def __init__(self, title: str, prompt: str, value: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(label(prompt, "Subtle"))
        self.field = QLineEdit(value)
        self.field.selectAll()
        layout.addWidget(self.field)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.field.setFocus()

    def text(self) -> str:
        return self.field.text().strip()


class KeyChoiceDialog(QDialog):
    def __init__(self, sample_name: str, options: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign sound")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(label(sample_name, "Section"))
        layout.addWidget(label("Choose the pad that plays this sample.", "Subtle"))
        self.choices = QComboBox()
        for key_id, description in options:
            self.choices.addItem(f"{key_id}  ·  {description}", key_id)
        layout.addWidget(self.choices)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def key_id(self) -> str:
        return str(self.choices.currentData())


class SoundPickerDialog(QDialog):
    def __init__(
        self,
        pad_id: str,
        samples: list[Sample],
        current: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(f"Sound for {pad_id}")
        self.setMinimumSize(440, 460)
        self._cleared = False
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(label(pad_id, "Section"))
        layout.addWidget(label("Choose the sound this pad plays.", "Subtle"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search sounds")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        layout.addWidget(self.list, 1)
        for sample in samples:
            item = QListWidgetItem(sample.name)
            item.setData(Qt.UserRole, sample.id)
            self.list.addItem(item)
            if sample.id == current:
                self.list.setCurrentItem(item)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        clear = buttons.addButton("Clear pad", QDialogButtonBox.ActionRole)
        clear.clicked.connect(self._clear)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _filter(self, text: str) -> None:
        term = text.strip().lower()
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setHidden(bool(term) and term not in item.text().lower())

    def _clear(self) -> None:
        self._cleared = True
        self.accept()

    def sample_id(self) -> str | None:
        if self._cleared:
            return None
        item = self.list.currentItem()
        if item is None:
            return None
        return str(item.data(Qt.UserRole))


class KeyCaptureDialog(QDialog):
    def __init__(self, pad_id: str, current: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Computer key")
        self.setMinimumWidth(340)
        self.pad_id = pad_id
        self.key = current
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(label(pad_id, "Section"))
        layout.addWidget(label("Press the key that should play this pad.", "Subtle"))
        layout.addWidget(label(current.upper() if current else "Not bound", "Value"))
        layout.addWidget(label("Backspace removes the key. Esc cancels.", "Subtle"))
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.reject()
            return
        if event.key() in (Qt.Key_Backspace, Qt.Key_Delete):
            self.key = ""
            self.accept()
            return
        if event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return
        text = event.text()
        if len(text) == 1 and text.isprintable() and not text.isspace():
            self.key = text.lower()
            self.accept()
            return
        super().keyPressEvent(event)


def confirm(parent, title: str, text: str, accept_label: str = "Continue") -> bool:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Question)
    accept = box.addButton(accept_label, QMessageBox.AcceptRole)
    box.addButton("Cancel", QMessageBox.RejectRole)
    box.exec()
    return box.clickedButton() is accept


def text_prompt(parent, title: str, text: str, value: str = "") -> str:
    entry, accepted = QInputDialog.getText(parent, title, text, QLineEdit.Normal, value)
    return entry.strip() if accepted else ""


def warn(parent, text: str, title: str = "PiChord") -> None:
    QMessageBox.warning(parent, title, text)


def info(parent, text: str, title: str = "PiChord") -> None:
    QMessageBox.information(parent, title, text)
