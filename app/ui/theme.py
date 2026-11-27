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
        border-right: 1px solid $border;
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
        text-align: left;
        padding: 12px 16px;
        background-color: transparent;
        border: none;
        border-radius: 10px;
        color: $muted;
    }
    QPushButton#Nav:hover { color: $text; background-color: $surface_alt; }
    QPushButton#Nav:checked { color: $accent_text; background-color: $accent; font-weight: 600; }
    QPushButton#Pad {
        background-color: $surface_alt;
        border: 1px solid $border;
        border-radius: 14px;
        color: $text;
        font-size: 14px;
        padding: 6px;
    }
    QPushButton#Pad[assigned="true"] { border-color: $mist; }
    QPushButton#Pad:pressed { background-color: $mist; color: $accent_text; }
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
