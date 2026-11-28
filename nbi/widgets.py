from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QWidget

from .theme import OFF


class Led(QWidget):
    """Small status light."""

    def __init__(self, color=OFF):
        super().__init__()
        self.setFixedSize(14, 14)
        self._c = QColor(color)

    def set_color(self, color):
        self._c = QColor(color)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._c)
        p.drawEllipse(QRectF(2, 2, 10, 10))


def hline():
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet("color: #3a2442;")
    return f
