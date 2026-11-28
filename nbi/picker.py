"""Freeze-frame screen region picker (works with any DPI scaling and several monitors)."""
import mss
from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget


class RegionPicker(QWidget):
    picked = Signal(object)      # [left, top, width, height] in physical screen pixels
    closed = Signal()

    def __init__(self, hint):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool)
        self.hint = hint
        with mss.mss() as sct:
            self.mon = sct.monitors[0]                # whole virtual desktop
            shot = sct.grab(self.mon)
        img = QImage(shot.rgb, shot.width, shot.height, 3 * shot.width, QImage.Format.Format_RGB888)
        self.pix = QPixmap.fromImage(img.copy())
        self.setGeometry(QGuiApplication.primaryScreen().virtualGeometry())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.a = self.b = None

    # selection rectangle in widget (logical) coordinates
    def _rect(self):
        return QRect(self.a, self.b).normalized() if self.a and self.b else QRect()

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(self.rect(), self.pix)
        p.fillRect(self.rect(), QColor(0, 0, 0, 130))
        r = self._rect()
        if not r.isNull():
            sx, sy = self.pix.width() / self.width(), self.pix.height() / self.height()
            p.drawPixmap(r, self.pix, QRect(int(r.x() * sx), int(r.y() * sy), int(r.width() * sx), int(r.height() * sy)))
            p.setPen(QPen(QColor("white"), 2))
            p.drawRect(r)
        p.setPen(QColor("white"))
        f = p.font()
        f.setPointSize(16)
        p.setFont(f)
        p.drawText(self.rect().adjusted(0, 40, 0, 0), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.hint)

    def mousePressEvent(self, e):
        self.a = self.b = e.position().toPoint()

    def mouseMoveEvent(self, e):
        if self.a:
            self.b = e.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, e):
        self.b = e.position().toPoint()
        r = self._rect()
        sx, sy = self.pix.width() / self.width(), self.pix.height() / self.height()
        if r.width() > 5 and r.height() > 5:
            self.picked.emit([self.mon["left"] + int(r.x() * sx), self.mon["top"] + int(r.y() * sy),
                              int(r.width() * sx), int(r.height() * sy)])
        self.close()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.close()

    def closeEvent(self, e):
        self.closed.emit()
        super().closeEvent(e)
