from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout

from app.formatting import format_duration, format_size
from app.library.models import Sample
from app.ui.widgets import label


class SampleDetailsDialog(QDialog):
    def __init__(self, sample: Sample, key_id: str | None, path: Path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sample details")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.addWidget(label(sample.name, "Title"))

        form = QFormLayout()
        form.setSpacing(8)
        rows = (
            ("Format", sample.format.upper()),
            ("Length", format_duration(sample.duration)),
            ("Size", format_size(sample.size)),
            ("Sample rate", f"{sample.sample_rate} Hz"),
            ("Channels", "Stereo" if sample.channels > 1 else "Mono"),
            ("Folder", sample.folder or "Library"),
            ("Assigned pad", key_id or "Not assigned"),
            ("Added", sample.added_at.replace("T", " ").replace("+00:00", " UTC")),
            ("File", str(path)),
        )
        for title, value in rows:
            form.addRow(label(title, "Subtle"), label(value, "Value"))
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.clicked.connect(self.accept)
        layout.addWidget(buttons)
