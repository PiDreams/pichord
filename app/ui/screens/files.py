from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.context import AppContext
from app.formatting import format_duration, format_size
from app.library.validation import ValidationError
from app.ui.widgets import ScreenHeader, TextPromptDialog, button, confirm, label, warn


class FilesScreen(QWidget):
    message = Signal(str)
    changed = Signal(str)

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header_row = QHBoxLayout()
        header_row.addWidget(ScreenHeader("Files", "Browse and organise sample folders"))
        header_row.addStretch(1)
        open_root = button("Open data folder")
        open_root.clicked.connect(self.open_root)
        header_row.addWidget(open_root, alignment=Qt.AlignTop)
        layout.addLayout(header_row)

        folder_row = QHBoxLayout()
        folder_row.addWidget(label("Folder", "Subtle"))
        self.folder_box = QComboBox()
        self.folder_box.currentIndexChanged.connect(self.refresh_files)
        folder_row.addWidget(self.folder_box, 1)
        new_folder = button("New folder")
        new_folder.clicked.connect(self.new_folder)
        folder_row.addWidget(new_folder)
        import_here = button("Import here", primary=True)
        import_here.clicked.connect(self.import_here)
        folder_row.addWidget(import_here)
        layout.addLayout(folder_row)

        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setAlternatingRowColors(False)
        layout.addWidget(self.list, 1)

        self.status = label("", "Subtle")
        layout.addWidget(self.status)

        actions = QHBoxLayout()
        for text, handler in (
            ("Rename", self.rename),
            ("Move to folder", self.move),
            ("Delete", self.delete),
        ):
            action = button(text, danger=(text == "Delete"))
            action.clicked.connect(handler)
            actions.addWidget(action)
        actions.addStretch(1)
        layout.addLayout(actions)

    def current_folder(self) -> str:
        value = self.folder_box.currentData()
        return str(value) if value else ""

    def selected_id(self) -> str | None:
        item = self.list.currentItem()
        if item is None:
            return None
        return item.data(Qt.UserRole)

    def refresh(self) -> None:
        current = self.current_folder()
        self.folder_box.blockSignals(True)
        self.folder_box.clear()
        self.folder_box.addItem("Library", "")
        for name in self.context.library.folders():
            self.folder_box.addItem(name, name)
        index = self.folder_box.findData(current)
        self.folder_box.setCurrentIndex(index if index >= 0 else 0)
        self.folder_box.blockSignals(False)
        self.refresh_files()

    def refresh_files(self) -> None:
        folder = self.current_folder()
        samples = self.context.library.list(folder=folder)
        self.list.clear()
        for sample in samples:
            item = QListWidgetItem(
                f"{sample.name}    {format_size(sample.size)}    {format_duration(sample.duration)}"
            )
            item.setData(Qt.UserRole, sample.id)
            self.list.addItem(item)
        self.status.setText(
            f"{len(samples)} samples in {folder or 'Library'}"
            if samples
            else "This folder is empty. Import a sample or move one here."
        )

    def open_root(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.context.paths.root)))

    def new_folder(self) -> None:
        dialog = TextPromptDialog("New folder", "Folder name", "", self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            folder = self.context.library.create_folder(dialog.text(), self.current_folder())
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        index = self.folder_box.findData(folder)
        if index >= 0:
            self.folder_box.setCurrentIndex(index)
        self.message.emit("Folder created.")

    def import_here(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import samples", "", "Audio files (*.wav *.mp3)"
        )
        if not paths:
            return
        folder = self.current_folder()
        errors: list[str] = []
        imported = 0
        for raw in paths:
            try:
                self.context.library.import_file(Path(raw), folder=folder)
            except (ValidationError, OSError) as exc:
                detail = getattr(exc, "message", str(exc))
                errors.append(f"{Path(raw).name}: {detail}")
            else:
                imported += 1
        self.refresh()
        if imported:
            self.message.emit(f"Imported {imported} sample{'s' if imported != 1 else ''}.")
            self.changed.emit("library")
        if errors:
            warn(self, "\n".join(errors[:6]))

    def rename(self) -> None:
        sample_id = self.selected_id()
        if sample_id is None:
            self.message.emit("Select a sample first.")
            return
        sample = self.context.library.get(sample_id)
        if sample is None:
            return
        dialog = TextPromptDialog("Rename sample", "New name", sample.name, self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            self.context.library.rename(sample.id, dialog.text())
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh_files()
        self.message.emit("Sample renamed.")
        self.changed.emit("library")

    def move(self) -> None:
        sample_id = self.selected_id()
        if sample_id is None:
            self.message.emit("Select a sample first.")
            return
        dialog = TextPromptDialog(
            "Move sample",
            "Destination folder (leave empty for the library root)",
            self.current_folder(),
            self,
        )
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            self.context.library.move(sample_id, dialog.text())
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        self.message.emit("Sample moved.")
        self.changed.emit("library")

    def delete(self) -> None:
        sample_id = self.selected_id()
        if sample_id is None:
            self.message.emit("Select a sample first.")
            return
        sample = self.context.library.get(sample_id)
        if sample is None:
            return
        if not confirm(self, "Delete sample", f"Delete {sample.name}? This removes the file from the library."):
            return
        try:
            self.context.library.delete(sample.id, playing=self.context.engine.active_keys)
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh_files()
        self.message.emit("Sample deleted.")
        self.changed.emit("library")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
