from __future__ import annotations

from string import Template

PALETTES: dict[str, dict[str, str]] = {
    "mocha": {
        "bg": "#171310",
        "surface": "#211b17",
        "surface_alt": "#2c2520",
        "border": "#3b3029",
        "text": "#f1e7dc",
        "muted": "#a99a8d",
        "accent": "#c9a27a",
        "accent_text": "#1b1512",
        "mist": "#8fb3c9",
        "ok": "#8fae88",
        "warn": "#d3a45f",
        "danger": "#c07a70",
        "input": "#1d1815",
        "screen": "#0c0a08",
    },
    "mist": {
        "bg": "#131a1f",
        "surface": "#1a242b",
        "surface_alt": "#233038",
        "border": "#33424c",
        "text": "#e6eff4",
        "muted": "#94a8b4",
        "accent": "#8fb3c9",
        "accent_text": "#0f171c",
        "mist": "#b9d3e2",
        "ok": "#8dbfa3",
        "warn": "#d8b473",
        "danger": "#cf8a83",
        "input": "#162027",
        "screen": "#091015",
    },
    "midnight": {
        "bg": "#0f1016",
        "surface": "#171923",
        "surface_alt": "#202331",
        "border": "#2e3345",
        "text": "#e8e9f2",
        "muted": "#969ab3",
        "accent": "#9c8cd8",
        "accent_text": "#14121c",
        "mist": "#8fb3c9",
        "ok": "#8fbc9f",
        "warn": "#d3b26f",
        "danger": "#c88a90",
        "input": "#13151d",
        "screen": "#07070c",
    },
}

QSS = Template(
    """
    QWidget {
        background-color: $bg;
        color: $text;
        font-family: "Segoe UI", "DejaVu Sans", sans-serif;
        font-size: 14px;
    }
    QMainWindow, QDialog { background-color: $bg; }
    QLabel { background: transparent; }
    QLabel#Title { font-size: 24px; font-weight: 600; }
    QLabel#Section { font-size: 16px; font-weight: 600; }
    QLabel#Subtle { color: $muted; font-size: 13px; }
    QLabel#Value { font-weight: 600; }
    QLabel#Chord { font-size: 34px; font-weight: 600; }
    QLabel#Badge {
        background-color: $surface_alt;
        border-radius: 10px;
        padding: 4px 10px;
        color: $muted;
    }
    QLabel#Good { color: $ok; }
    QLabel#Warn { color: $warn; }
    QLabel#Error { color: $danger; }
    QFrame#Panel {
        background-color: $surface;
        border: 1px solid $border;
        border-radius: 14px;
    }
    QFrame#NavPanel {
        background-color: $surface;
        border-bottom: 1px solid $border;
    }
    QPushButton {
        background-color: $surface_alt;
        border: 1px solid $border;
        border-radius: 10px;
        padding: 9px 14px;
        color: $text;
    }
    QPushButton:hover { border-color: $accent; }
    QPushButton:pressed { background-color: $accent; color: $accent_text; }
    QPushButton:disabled { color: $muted; border-color: $surface; }
    QPushButton#Primary {
        background-color: $accent;
        color: $accent_text;
        border: none;
        font-weight: 600;
    }
    QPushButton#Primary:hover { background-color: $mist; }
    QPushButton#Danger { color: $danger; border-color: $danger; }
    QPushButton#Nav {
        text-align: center;
        padding: 10px 12px;
        background-color: transparent;
        border: none;
        border-radius: 10px;
        color: $muted;
    }
    QPushButton#Nav:hover { color: $text; background-color: $surface_alt; }
    QPushButton#Nav:checked { color: $accent_text; background-color: $accent; font-weight: 600; }
    QPushButton#Pad {
        background-color: $text;
        border: 2px solid $border;
        border-radius: 12px;
        padding: 0;
    }
    QLabel#PadKey {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2px;
        color: $accent_text;
    }
    QLabel#PadName {
        font-size: 17px;
        font-weight: 600;
        color: $accent_text;
    }
    QPushButton#Pad[assigned="false"] { background-color: $surface_alt; }
    QPushButton#Pad[assigned="false"] QLabel#PadKey { color: $muted; }
    QPushButton#Pad[assigned="false"] QLabel#PadName { color: $muted; font-weight: 500; }
    QPushButton#Pad[looping="true"] { background-color: $accent; }
    QPushButton#Pad[selected="true"] { border: 3px solid $mist; }
    QPushButton#Pad:pressed { background-color: $mist; }
    QFrame#OledScreen {
        background-color: $screen;
        border: 1px solid $surface_alt;
        border-radius: 10px;
    }
    QFrame#OledTrack {
        background-color: $screen;
        border: 1px solid $border;
        border-radius: 6px;
    }
    QLabel#OledText {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 12px;
        color: $muted;
    }
    QLabel#OledValue {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 14px;
        color: $text;
    }
    QLabel#OledChord {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 62px;
        font-weight: 700;
        letter-spacing: 2px;
        color: $text;
    }
    QPushButton#PatchStep {
        background-color: $surface_alt;
        border: 1px solid $border;
        border-radius: 6px;
        padding: 4px 0;
        font-size: 12px;
        color: $text;
    }
    QPushButton#PatchStep:hover { border-color: $accent; color: $accent; }
    QLabel#PatchName {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 15px;
        letter-spacing: 3px;
        color: $accent;
    }
    QLabel#OledNotes {
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 13px;
        letter-spacing: 2px;
        color: $accent;
    }
    QFrame#TrackRow {
        background-color: $surface_alt;
        border: 1px solid $border;
        border-radius: 8px;
    }
    QPushButton#ScreenTab {
        background-color: $screen;
        border: 1px solid $border;
        border-radius: 6px;
        padding: 6px 10px;
        font-family: "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 12px;
        letter-spacing: 1px;
        color: $muted;
    }
    QPushButton#ScreenTab[tint="loops"] { color: $mist; }
    QPushButton#ScreenTab[tint="key"] { color: $warn; }
    QPushButton#ScreenTab[tint="sound"] { color: $accent; }
    QPushButton#ScreenTab[tint="loops"]:checked { background-color: $surface_alt; color: $text; border-color: $text; }
    QPushButton#ScreenTab[tint="key"]:checked { background-color: $warn; color: $accent_text; border-color: $warn; }
    QPushButton#ScreenTab[tint="sound"]:checked { background-color: $accent; color: $accent_text; border-color: $accent; }
    QPushButton#KeyBind {
        background-color: $surface_alt;
        border: 1px solid $border;
        border-radius: 10px;
        padding: 4px;
        font-size: 12px;
        min-height: 40px;
    }
    QPushButton#KeyBind:hover { border-color: $mist; }
    QLineEdit, QComboBox, QSpinBox {
        background-color: $input;
        border: 1px solid $border;
        border-radius: 8px;
        padding: 8px 10px;
        color: $text;
    }
    QLineEdit:focus, QComboBox:focus { border-color: $accent; }
    QComboBox QAbstractItemView {
        background-color: $surface;
        border: 1px solid $border;
        selection-background-color: $accent;
        selection-color: $accent_text;
    }
    QCheckBox { background: transparent; padding: 4px; }
    QSlider::groove:horizontal { height: 6px; background-color: $surface_alt; border-radius: 3px; }
    QSlider::sub-page:horizontal { background-color: $accent; border-radius: 3px; }
    QSlider::handle:horizontal {
        background-color: $text;
        width: 18px;
        margin: -7px 0;
        border-radius: 9px;
    }
    QTableWidget, QListWidget {
        background-color: $surface;
        border: 1px solid $border;
        border-radius: 12px;
        gridline-color: $border;
        selection-background-color: $accent;
        selection-color: $accent_text;
    }
    QHeaderView::section {
        background-color: $surface_alt;
        color: $muted;
        padding: 8px;
        border: none;
    }
    QTableWidget::item { padding: 6px; }
    QScrollBar:vertical { background: transparent; width: 10px; margin: 4px; }
    QScrollBar::handle:vertical { background-color: $surface_alt; border-radius: 5px; min-height: 24px; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
    QStatusBar { background-color: $surface; color: $muted; }
    QToolTip {
        background-color: $surface_alt;
        color: $text;
        border: 1px solid $border;
        padding: 6px;
    }
    QMessageBox { background-color: $surface; }
    """
)


def palette(name: str) -> dict[str, str]:
    return PALETTES.get(name, PALETTES["mocha"])


def stylesheet(name: str) -> str:
    return QSS.substitute(palette(name))
