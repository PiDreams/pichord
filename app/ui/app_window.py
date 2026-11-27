from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import VERSION
from app.context import AppContext
from app.input.hotkeys import bindings as keyboard_bindings
from app.input.keyboard import PadKeyboard
from app.sharing.queue import QUEUED, UPLOADING
from app.ui.screens.files import FilesScreen
from app.ui.screens.home import HomeScreen
from app.ui.screens.library import LibraryScreen
from app.ui.screens.settings import SettingsScreen
from app.ui.screens.sounds import SoundsScreen
from app.ui.screens.sync import SyncScreen
from app.ui.widgets import NavButton, label


class MainWindow(QMainWindow):
    theme_changed = Signal(str)

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context
        self.setWindowTitle("PiChord")
        self.resize(760, 1120)
        self.setMinimumSize(620, 820)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_nav())

        self.stack = QStackedWidget()
        self.home = HomeScreen(context)
        self.sounds = SoundsScreen(context)
        self.library = LibraryScreen(context)
        self.files = FilesScreen(context)
        self.sharing = SyncScreen(context)
        self.settings = SettingsScreen(context)
        self.screens = {
            "home": self.home,
            "sounds": self.sounds,
            "library": self.library,
            "files": self.files,
            "sharing": self.sharing,
            "settings": self.settings,
        }
        for screen in self.screens.values():
            self.stack.addWidget(screen)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")
        self.keyboard = PadKeyboard(self, keyboard_bindings(context.settings.get("keyboard_map")), self)
        self._wire()
        self._timer = QTimer(self)
        self._timer.setInterval(4000)
        self._timer.timeout.connect(self._refresh_status)
        self._timer.start()
        self._refresh_status()

    def _build_nav(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("NavPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.setSpacing(10)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        brand.addWidget(label("PiChord", "Title"), alignment=Qt.AlignBottom)
        brand.addWidget(label("PiDream Studios", "Subtle"), alignment=Qt.AlignBottom)
        brand.addStretch(1)
        brand.addWidget(label(f"v{VERSION}", "Subtle"), alignment=Qt.AlignBottom)
        layout.addLayout(brand)
        nav_row = QHBoxLayout()
        nav_row.setSpacing(8)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        entries = (
            ("Home", "home"),
            ("Sounds", "sounds"),
            ("Library", "library"),
            ("Files", "files"),
            ("Sharing", "sharing"),
            ("Settings", "settings"),
        )
        for index, (title, key) in enumerate(entries):
            nav = NavButton(title)
            nav.clicked.connect(lambda checked=False, name=key: self.open_screen(name))
            self.nav_group.addButton(nav, index)
            nav_row.addWidget(nav, 1)
            if index == 0:
                nav.setChecked(True)
        layout.addLayout(nav_row)
        return panel

    def _wire(self) -> None:
        self.keyboard.pad_pressed.connect(self.home.trigger_pad)
        self.keyboard.stop_requested.connect(self.home.stop_all)
        self.home.message.connect(self._show_message)
        self.home.keyboard_changed.connect(self._reload_keyboard)
        self.sounds.message.connect(self._show_message)
        self.sounds.changed.connect(self._on_preset_loaded)
        self.library.message.connect(self._show_message)
        self.library.changed.connect(self._on_library_changed)
        self.files.message.connect(self._show_message)
        self.files.changed.connect(self._on_library_changed)
        self.sharing.message.connect(self._show_message)
        self.settings.message.connect(self._show_message)
        self.settings.theme_changed.connect(self.theme_changed.emit)
        self.settings.settings_saved.connect(self._refresh_status)
        self.settings.settings_saved.connect(self._reload_keyboard)

    def open_screen(self, name: str) -> None:
        screen = self.screens.get(name)
        if screen is None:
            return
        self.stack.setCurrentWidget(screen)
        index = list(self.screens).index(name)
        button = self.nav_group.button(index)
        if button is not None:
            button.setChecked(True)
        if name == "sharing":
            self.sharing.refresh()
        if name == "sounds":
            self.sounds.refresh()

    def _on_preset_loaded(self) -> None:
        self.settings.refresh()
        self.home.refresh()

    def _on_library_changed(self, _reason: str) -> None:
        self.home.refresh()
        if self.stack.currentWidget() is self.sharing:
            self.sharing.refresh()

    def _show_message(self, text: str) -> None:
        self.statusBar().showMessage(text, 6000)

    def _reload_keyboard(self) -> None:
        self.keyboard.set_mapping(keyboard_bindings(self.context.settings.get("keyboard_map")))
        self.home.refresh()

    def _refresh_status(self) -> None:
        engine = self.context.engine
        parts = ["Audio ready" if engine.available else "Audio unavailable"]
        stats = self.context.queue.stats()
        waiting = stats[QUEUED] + stats[UPLOADING]
        if waiting:
            parts.append(f"{waiting} upload{'s' if waiting != 1 else ''} waiting")
        if self.context.sync is not None and self.context.settings.get("sharing_enabled"):
            parts.append("Sharing on")
        self.statusBar().showMessage("   ·   ".join(parts))

    def closeEvent(self, event) -> None:
        self.context.settings.save()
        self.context.stop_sync()
        super().closeEvent(event)
