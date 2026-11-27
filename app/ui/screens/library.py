from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.audio.engine import AudioError
from app.context import AppContext
from app.formatting import format_duration, format_size, size_limit_label
from app.library import starters
from app.library.models import Sample
from app.library.validation import ValidationError
from app.ui.screens.details import SampleDetailsDialog
from app.ui.widgets import KeyChoiceDialog, ScreenHeader, TextPromptDialog, button, confirm, label, warn

COLUMNS = ("Name", "Format", "Length", "Size", "Folder")


class LibraryScreen(QWidget):
    message = Signal(str)
    changed = Signal(str)

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header_row = QHBoxLayout()
        header_row.addWidget(ScreenHeader("Sample library", f"WAV and MP3 up to {size_limit_label()} per file"))
        header_row.addStretch(1)
        import_button = button("Import samples", primary=True)
        import_button.clicked.connect(self.import_samples)
        header_row.addWidget(import_button, alignment=Qt.AlignTop)
        layout.addLayout(header_row)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name")
        self.search.textChanged.connect(self.refresh)
        filters.addWidget(self.search, 1)
        self.folder_filter = QComboBox()
        self.folder_filter.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.folder_filter)
        self.sort_box = QComboBox()
        self.sort_box.addItem("Name", "name")
        self.sort_box.addItem("Newest", "date")
        self.sort_box.addItem("Largest", "size")
        self.sort_box.addItem("Longest", "duration")
        self.sort_box.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.sort_box)
        layout.addLayout(filters)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setColumnWidth(0, 240)
        self.table.setColumnWidth(1, 70)
        self.table.setColumnWidth(2, 80)
        self.table.setColumnWidth(3, 80)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(lambda _: self.preview())
        layout.addWidget(self.table, 1)

        self.status = label("No samples yet. Import a WAV or MP3 to get started.", "Subtle")
        layout.addWidget(self.status)

        actions = QGridLayout()
        actions.setSpacing(8)
        for index, (text, handler) in enumerate((
            ("Preview", self.preview),
            ("Assign to pad", self.assign),
            ("Queue upload", self.queue_upload),
            ("Rename", self.rename),
            ("Details", self.details),
            ("Delete", self.delete),
            ("Starter sounds", self.add_starters),
        )):
            action = button(text, danger=(text == "Delete"))
            action.clicked.connect(handler)
            actions.addWidget(action, index // 3, index % 3)
        layout.addLayout(actions)

    def selected(self) -> Sample | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        sample_id = item.data(Qt.UserRole)
        return self.context.library.get(sample_id) if sample_id else None

    def refresh_folders(self) -> None:
        current = self.folder_filter.currentData()
        self.folder_filter.blockSignals(True)
        self.folder_filter.clear()
        self.folder_filter.addItem("All folders", None)
        for name in self.context.library.folders():
            self.folder_filter.addItem(name, name)
        index = self.folder_filter.findData(current)
        self.folder_filter.setCurrentIndex(index if index >= 0 else 0)
        self.folder_filter.blockSignals(False)

    def refresh(self) -> None:
        self.refresh_folders()
        samples = self.context.library.list(
            self.search.text(),
            self.sort_box.currentData() or "name",
            self.folder_filter.currentData(),
        )
        self.table.setRowCount(len(samples))
        for row, sample in enumerate(samples):
            values = (
                sample.name,
                sample.format.upper(),
                format_duration(sample.duration),
                format_size(sample.size),
                sample.folder or "Library",
            )
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if column == 0:
                    item.setData(Qt.UserRole, sample.id)
                if column in (1, 2, 3):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(row, column, item)
        if samples:
            self.status.setText(f"{len(samples)} samples in this view")
        else:
            self.status.setText("No samples match this view. Import a WAV or MP3 to get started.")

    def import_samples(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import samples", "", "Audio files (*.wav *.mp3)"
        )
        if not paths:
            return
        folder = self.folder_filter.currentData() or ""
        imported = 0
        errors: list[str] = []
        for raw in paths:
            try:
                self.context.library.import_file(Path(raw), folder=folder)
            except ValidationError as exc:
                errors.append(f"{Path(raw).name}: {exc.message}")
            except OSError as exc:
                errors.append(f"{Path(raw).name}: {exc}")
            else:
                imported += 1
        self.refresh()
        if imported:
            self.message.emit(f"Imported {imported} sample{'s' if imported != 1 else ''}.")
            self.changed.emit("library")
        if errors:
            warn(self, "\n".join(errors[:6]))

    def preview(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        try:
            self.context.engine.trigger("preview", sample.path(self.context.paths), 1.0)
        except AudioError as exc:
            self.message.emit(exc.message)
            return
        self.message.emit(f"Playing {sample.name}")

    def assign(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        options: list[tuple[str, str]] = []
        for key_id, assignment in self.context.keymap.load().items():
            name = "Empty"
            if assignment.sample_id:
                other = self.context.library.get(assignment.sample_id)
                name = other.name if other is not None else "Missing sample"
            options.append((key_id, name))
        dialog = KeyChoiceDialog(sample.name, options, self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            self.context.keymap.assign(dialog.key_id(), sample.id)
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.message.emit(f"{sample.name} is assigned to {dialog.key_id()}.")
        self.changed.emit("keymap")

    def add_starters(self) -> None:
        if not starters.available():
            self.message.emit("The starter sounds are missing from this build.")
            return
        added = starters.install(self.context.library, self.context.keymap)
        self.refresh()
        if not added:
            self.message.emit("Every pad already has a sound.")
            return
        self.message.emit(f"Added {added} starter sound{'s' if added != 1 else ''} and put them on the pads.")
        self.changed.emit("keymap")

    def rename(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        dialog = TextPromptDialog("Rename sample", "New name", sample.name, self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            self.context.library.rename(sample.id, dialog.text())
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        self.message.emit("Sample renamed.")
        self.changed.emit("library")

    def details(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        key_id = self.context.keymap.key_for_sample(sample.id)
        dialog = SampleDetailsDialog(sample, key_id, sample.path(self.context.paths), self)
        dialog.exec()

    def queue_upload(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        try:
            self.context.queue.enqueue(
                sample.id,
                str(sample.path(self.context.paths)),
                sample.size,
                sample.name,
            )
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.message.emit("Upload queued. It sends when a connection and sharing service are ready.")

    def delete(self) -> None:
        sample = self.selected()
        if sample is None:
            self.message.emit("Select a sample first.")
            return
        if not confirm(self, "Delete sample", f"Delete {sample.name}? This removes the file from the library."):
            return
        try:
            self.context.library.delete(sample.id, playing=self.context.engine.active_keys)
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        self.message.emit("Sample deleted.")
        self.changed.emit("library")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
