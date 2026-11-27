from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.context import AppContext
from app.library.validation import ValidationError
from app.sharing.queue import CANCELLED, COMPLETED, FAILED, QUEUED, UPLOADING
from app.ui.widgets import Panel, ScreenHeader, button, confirm, label, warn

COLUMNS = ("Sample", "State", "Tries", "Progress", "Updated", "Message")


class SyncScreen(QWidget):
    message = Signal(str)

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header_row = QHBoxLayout()
        header_row.addWidget(ScreenHeader("Sharing", "Offline-first upload backlog"))
        header_row.addStretch(1)
        refresh = button("Refresh")
        refresh.clicked.connect(self.refresh)
        header_row.addWidget(refresh, alignment=Qt.AlignTop)
        layout.addLayout(header_row)

        status = Panel()
        status_layout = QVBoxLayout(status)
        status_layout.setContentsMargins(18, 14, 18, 14)
        status_layout.setSpacing(6)
        self.service = label("", "Value")
        status_layout.addWidget(self.service)
        self.worker = label("", "Subtle")
        status_layout.addWidget(self.worker)
        self.summary = label("", "Subtle")
        status_layout.addWidget(self.summary)
        layout.addWidget(status)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setColumnWidth(0, 240)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 60)
        self.table.setColumnWidth(3, 90)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)

        self.empty = label("", "Subtle")
        layout.addWidget(self.empty)

        actions = QHBoxLayout()
        retry = button("Retry selected")
        retry.clicked.connect(self.retry)
        actions.addWidget(retry)
        cancel = button("Cancel selected")
        cancel.clicked.connect(self.cancel)
        actions.addWidget(cancel)
        clear = button("Clear finished")
        clear.clicked.connect(self.clear_finished)
        actions.addWidget(clear)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.timer = QTimer(self)
        self.timer.setInterval(4000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

    def selected_id(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        value = item.data(Qt.UserRole)
        return str(value) if value else None

    def refresh(self) -> None:
        settings = self.context.settings
        url = str(settings.get("sharing_url") or "")
        if url:
            self.service.setText(f"Service: {url}")
        else:
            self.service.setText("No sharing service configured yet. Add one in Settings.")
        if self.context.sync is not None and settings.get("sharing_enabled"):
            detail = self.context.sync.last_error or "Queue worker is running."
            self.worker.setText(detail)
        elif self.context.queue.entries():
            self.worker.setText("Queue worker is stopped. Uploads stay saved on this device.")
        else:
            self.worker.setText("Nothing has been queued for sharing.")

        stats = self.context.queue.stats()
        waiting = stats[QUEUED] + stats[UPLOADING]
        self.summary.setText(
            f"{waiting} waiting · {stats[COMPLETED]} completed · "
            f"{stats[FAILED]} failed · {stats[CANCELLED]} cancelled"
        )

        entries = self.context.queue.entries()
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            values = (
                entry.sample_name or "Untitled",
                entry.state,
                str(entry.attempts),
                f"{int(round(entry.progress * 100))}%",
                entry.updated_at.replace("T", " ").replace("+00:00", " UTC"),
                entry.error or "",
            )
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if column == 0:
                    item.setData(Qt.UserRole, entry.id)
                self.table.setItem(row, column, item)

        if entries:
            self.empty.setText("")
        else:
            self.empty.setText("Queue a sample from the library and it will appear here.")

    def retry(self) -> None:
        entry_id = self.selected_id()
        if entry_id is None:
            self.message.emit("Select a queue entry first.")
            return
        try:
            self.context.queue.retry(entry_id)
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        self.message.emit("Upload queued for another attempt.")

    def cancel(self) -> None:
        entry_id = self.selected_id()
        if entry_id is None:
            self.message.emit("Select a queue entry first.")
            return
        if not confirm(self, "Cancel upload", "Remove this upload from the backlog?"):
            return
        try:
            self.context.queue.cancel(entry_id)
        except ValidationError as exc:
            warn(self, exc.message)
            return
        self.refresh()
        self.message.emit("Upload cancelled.")

    def clear_finished(self) -> None:
        removed = self.context.queue.clear_finished()
        self.refresh()
        if removed:
            self.message.emit(f"Removed {removed} finished entries.")
        else:
            self.message.emit("There are no finished entries to clear.")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
