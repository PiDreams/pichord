from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.context import AppContext
from app.library.presets import Preset, apply_to, capture
from app.ui.widgets import Panel, ScreenHeader, button, confirm, label, text_prompt


class SoundsScreen(QWidget):
    message = Signal(str)
    changed = Signal()

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context
        self._items: list[Preset] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 16)
        layout.setSpacing(12)
        layout.addWidget(ScreenHeader("Sounds", "Presets hold the synth, the patch and the effects"))

        panel = Panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 16)
        panel_layout.setSpacing(10)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search presets")
        self.search.textChanged.connect(lambda _text: self.refresh())
        panel_layout.addWidget(self.search)

        self.list = QListWidget()
        self.list.setMinimumHeight(360)
        self.list.itemDoubleClicked.connect(lambda _item: self.load())
        panel_layout.addWidget(self.list, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        load = button("Load", primary=True)
        load.clicked.connect(self.load)
        actions.addWidget(load)
        save = button("Save current")
        save.clicked.connect(self.save_current)
        actions.addWidget(save)
        rename = button("Rename")
        rename.clicked.connect(self.rename)
        actions.addWidget(rename)
        copy = button("Duplicate")
        copy.clicked.connect(self.duplicate)
        actions.addWidget(copy)
        remove = button("Delete")
        remove.setObjectName("Danger")
        remove.clicked.connect(self.delete)
        actions.addWidget(remove)
        actions.addStretch(1)
        panel_layout.addLayout(actions)
        layout.addWidget(panel, 1)

        hint = label(
            "Save current stores the engine, patch, volume and effects on screen right now. "
            "Double-click a preset to load it.",
            "Subtle",
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.status = label("", "Subtle")
        layout.addWidget(self.status)

    def _store(self):
        return self.context.presets

    def _selected(self) -> Preset | None:
        item = self.list.currentItem()
        if item is None:
            return None
        preset_id = str(item.data(Qt.UserRole))
        return next((preset for preset in self._items if preset.id == preset_id), None)

    def refresh(self) -> None:
        store = self._store()
        if store is None:
            self.status.setText("Presets are unavailable in this session.")
            return
        self._items = store.list(self.search.text())
        current = self.list.currentItem()
        keep = str(current.data(Qt.UserRole)) if current is not None else ""
        self.list.clear()
        for preset in self._items:
            marker = "" if preset.factory else "   ·   edited"
            item = QListWidgetItem(f"{preset.name}   ·   {preset.category}{marker}")
            item.setData(Qt.UserRole, preset.id)
            self.list.addItem(item)
            if preset.id == keep:
                self.list.setCurrentItem(item)
        count = len(self._items)
        self.status.setText(f"{count} presets." if count else "No presets yet. Save the current sound.")

    def load(self) -> None:
        preset = self._selected()
        if preset is None:
            self.message.emit("Pick a preset first.")
            return
        settings = self.context.settings
        apply_to(settings, preset)
        settings.save()
        self.context.engine.set_master_volume(preset.volume)
        self.context.engine.configure_synth(settings.get("synth"))
        self.context.engine.configure_effects(
            settings.get("effects"),
            settings.get("effect_order"),
            str(settings.get("effect_filter")),
            float(settings.get("effect_cutoff")),
        )
        self.message.emit(f"{preset.name} loaded.")
        self.changed.emit()

    def save_current(self) -> None:
        store = self._store()
        if store is None:
            return
        name = text_prompt(self, "Save preset", "Name this sound", "My sound")
        if not name:
            return
        preset = store.create(name, capture(self.context.settings))
        self.refresh()
        self.message.emit(f"{preset.name} saved.")

    def rename(self) -> None:
        store = self._store()
        preset = self._selected()
        if store is None or preset is None:
            self.message.emit("Pick a preset first.")
            return
        name = text_prompt(self, "Rename preset", "New name", preset.name)
        if not name:
            return
        if store.rename(preset.id, name):
            self.refresh()
            self.message.emit("Preset renamed.")
        else:
            self.message.emit("That name cannot be used.")

    def duplicate(self) -> None:
        store = self._store()
        preset = self._selected()
        if store is None or preset is None:
            self.message.emit("Pick a preset first.")
            return
        copied = store.duplicate(preset.id)
        if copied is None:
            self.message.emit("The preset could not be copied.")
            return
        self.refresh()
        self.message.emit(f"{copied.name} created.")

    def delete(self) -> None:
        store = self._store()
        preset = self._selected()
        if store is None or preset is None:
            self.message.emit("Pick a preset first.")
            return
        if not confirm(self, "Delete preset", f"Delete {preset.name}?"):
            return
        if store.delete(preset.id):
            self.refresh()
            self.message.emit(f"{preset.name} deleted.")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
