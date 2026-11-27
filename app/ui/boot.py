from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from app.ui.theme import palette

CAT = (
    "..##........##..",
    "..###......###..",
    "..#o##....##o#..",
    "..#ooo####ooo#..",
    "..############..",
    ".##.#######.##..",
    ".##..#####..##..",
    ".##..#####..##..",
    "..####...####...",
    "...##.....##....",
)


class BootSplash(QWidget):
    finished = Signal()

    def __init__(self, reduced_motion: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("BootSplash")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self._reduced = bool(reduced_motion)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._elapsed = QElapsedTimer()
        self._duration = 3200
        self._emitted = False

    def start(self) -> None:
        self._elapsed.start()
        self.showFullScreen()
        self.setFocus()
        self._timer.start()

    def finish(self) -> None:
        self._timer.stop()
        self.hide()
        if not self._emitted:
            self._emitted = True
            self.finished.emit()

    def mousePressEvent(self, event) -> None:
        self.finish()

    def keyPressEvent(self, event) -> None:
        self.finish()

    def _tick(self) -> None:
        if self._reduced:
            self.repaint()
            self.finish()
            return
        if self._elapsed.elapsed() >= self._duration:
            self.finish()
            return
        self.repaint()

    def paintEvent(self, event) -> None:
        colors = palette("mocha")
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.fillRect(self.rect(), QColor(colors["bg"]))
        width = self.width()
        height = self.height()

        progress = 1.0 if self._reduced else min(1.0, self._elapsed.elapsed() / 2400.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(colors["surface_alt"]))
        for index in range(14):
            x = int(width * (0.08 + index * 0.066))
            y = int(height * (0.18 + (index % 5) * 0.055))
            painter.drawEllipse(QRectF(x, y, 4, 4))

        pixel = max(4, min(12, int(width / 160)))
        cat_width = len(CAT[0]) * pixel
        travel = width + cat_width
        cat_x = int(progress * travel) - cat_width
        cat_y = int(height * 0.42)
        painter.setBrush(QColor(colors["accent"]))
        for row_index, row in enumerate(CAT):
            for column_index, cell in enumerate(row):
                if cell == ".":
                    continue
                painter.setBrush(QColor(colors["mist"]) if cell == "o" else QColor(colors["accent"]))
                painter.drawRect(
                    QRectF(
                        cat_x + column_index * pixel,
                        cat_y + row_index * pixel,
                        pixel,
                        pixel,
                    )
                )

        if progress > 0.62:
            alpha = min(1.0, (progress - 0.62) / 0.28)
            painter.setOpacity(alpha)
            painter.setPen(QColor(colors["text"]))
            title_font = QFont(self.font())
            title_font.setPointSize(max(22, int(width / 34)))
            title_font.setWeight(QFont.DemiBold)
            painter.setFont(title_font)
            title_rect = QRectF(0, height * 0.6, width, height * 0.1)
            painter.drawText(title_rect, Qt.AlignCenter, "PiChord")
            painter.setPen(QColor(colors["muted"]))
            credit_font = QFont(self.font())
            credit_font.setPointSize(max(9, int(width / 110)))
            painter.setFont(credit_font)
            painter.drawText(
                QRectF(0, height * 0.7, width, height * 0.06),
                Qt.AlignCenter,
                "PiDream Studios",
            )
            painter.setOpacity(1.0)

        painter.setPen(QColor(colors["muted"]))
        hint_font = QFont(self.font())
        hint_font.setPointSize(9)
        painter.setFont(hint_font)
        painter.drawText(
            QRectF(0, height - 48, width, 24),
            Qt.AlignCenter,
            "Touch to skip",
        )
        painter.end()
