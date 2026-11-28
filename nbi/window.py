"""The NBI shell: frameless, rounded, draggable, resizable, lockable window with a custom title bar."""
from PySide6.QtCore import QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox,
                               QProgressDialog, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from . import APP_NAME, ORG_NAME, VERSION, i18n
from .core import updater
from .core.asyncutil import run_async
from .core.notify import Notifier
from .core.sound import play_alarm
from .i18n import tr
from .paths import resource
from .tabs.clicker import ClickerTab
from .tabs.lobby import LobbyTab
from .tabs.notes import NotesTab
from .tabs.prices import PricesTab
from .tabs.scanner import ScannerTab
from .tabs.settings import SettingsTab
from .tabs.tasks import TasksTab
from .tabs.timers import TimersTab
from .theme import BG, GRAY, INDIGO, PURPLE, PURPLE_HI, TINT

EDGE = 7
BAR_H = 64
RADIUS = 18


class TitleBar(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 6, 0)
        lay.setSpacing(6)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(resource("assets", "nbi.png"))).scaled(
            42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        lay.addWidget(logo)
        box = QVBoxLayout()
        box.setSpacing(0)
        t = QLabel(APP_NAME.upper())
        t.setStyleSheet("font-size:17px;font-weight:bold;")
        s = QLabel(f"{ORG_NAME}  ·  v{VERSION}")
        s.setStyleSheet(f"color:{GRAY};font-size:11px;")
        box.addStretch()
        box.addWidget(t)
        box.addWidget(s)
        box.addStretch()
        lay.addLayout(box)
        lay.addStretch()

        def btn(text, cb, name="titlebtn", checkable=False):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setCheckable(checkable)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(cb)
            lay.addWidget(b)
            return b

        self.lock_btn = btn("🔒", lambda: shell.set_locked(self.lock_btn.isChecked()), checkable=True)
        self.pin_btn = btn("📌", lambda: shell.set_on_top(self.pin_btn.isChecked()), checkable=True)
        btn("—", shell.showMinimized)
        self.max_btn = btn("▢", shell.toggle_max)
        btn("✕", shell.close, "closebtn")

    def retranslate(self):
        self.lock_btn.setToolTip(tr("tip_lock"))
        self.pin_btn.setToolTip(tr("tip_pin"))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self.shell.locked and not self.shell.isMaximized():
            h = self.shell.windowHandle()
            if h:
                h.startSystemMove()

    def mouseDoubleClickEvent(self, e):
        self.shell.toggle_max()


class Shell(QWidget):
    def __init__(self, settings):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.settings = settings
        self.s = settings.data
        i18n.set_language(self.s["lang"])
        self.notifier = Notifier(settings)
        self.locked = bool(self.s["locked"])
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(resource("assets", "nbi.png"))))
        self.setMinimumSize(700, 580)
        self.resize(900, 700)
        if self.s.get("always_on_top"):
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        g = self.s.get("geometry")
        if g and len(g) == 4:
            scr = QApplication.primaryScreen().availableGeometry()
            x = min(max(g[0], scr.left() - 200), scr.right() - 100)
            y = min(max(g[1], scr.top()), scr.bottom() - 100)
            self.setGeometry(x, y, max(g[2], 700), max(g[3], 580))
        self.setWindowOpacity(float(self.s.get("opacity", 1.0)))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(EDGE + 1, EDGE + 1, EDGE + 1, EDGE + 1)
        self.body = QWidget()
        self.body.setCursor(Qt.CursorShape.ArrowCursor)      # children do not inherit the resize cursors
        outer.addWidget(self.body)
        bl = QVBoxLayout(self.body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        self.titlebar = TitleBar(self)
        self.titlebar.setFixedHeight(BAR_H - EDGE - 1)
        bl.addWidget(self.titlebar)

        main = QHBoxLayout()
        main.setContentsMargins(6, 12, 6, 6)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setFixedWidth(150)
        self.nav.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.stack = QStackedWidget()
        main.addWidget(self.nav)
        main.addWidget(self.stack, 1)
        bl.addLayout(main, 1)

        self.scanner = ScannerTab(self)
        self.timers = TimersTab(self)
        self.tasks = TasksTab(self)
        self.settings_tab = SettingsTab(self)
        self.tabs = [("lobby", LobbyTab(self)), ("scanner", self.scanner), ("prices", PricesTab(self)),
                     ("notes", NotesTab(self)), ("tasks", self.tasks), ("timers", self.timers),
                     ("clicker", ClickerTab(self)), ("settings", self.settings_tab)]
        for _, w in self.tabs:
            self.nav.addItem(QListWidgetItem())
            self.stack.addWidget(w)
        self.nav.currentRowChanged.connect(self._nav_changed)
        self.nav.setCurrentRow(min(int(self.s.get("nav", 0)), len(self.tabs) - 1))

        self.titlebar.lock_btn.setChecked(self.locked)
        self.titlebar.pin_btn.setChecked(bool(self.s.get("always_on_top")))
        self._geo_timer = QTimer(self)
        self._geo_timer.setSingleShot(True)
        self._geo_timer.timeout.connect(self._save_geometry)
        self._toast = None
        self.retranslate()
        if self.s.get("maximized"):
            self.showMaximized()
        if self.s.get("check_updates", True):
            QTimer.singleShot(5000, lambda: self.check_updates(False))

    # ------------------------------------------------------------ language / navigation
    def _nav_changed(self, i):
        self.stack.setCurrentIndex(i)
        self.s["nav"] = i
        self.settings.save()

    def set_language(self, code):
        i18n.set_language(code)
        self.s["lang"] = code
        self.settings.save()
        self.retranslate()

    def retranslate(self):
        for i, (key, w) in enumerate(self.tabs):
            self.nav.item(i).setText("◆  " + tr("nav_" + key))
            w.retranslate()
        self.titlebar.retranslate()
        self._set_lock_look()

    # ------------------------------------------------------------ window state
    def _set_lock_look(self):
        self.titlebar.lock_btn.setText("🔒" if self.locked else "🔓")
        self.titlebar.max_btn.setEnabled(not self.locked)

    def set_locked(self, v):
        self.locked = bool(v)
        self.s["locked"] = self.locked
        self.settings.save()
        self.titlebar.lock_btn.setChecked(self.locked)
        self._set_lock_look()
        self.settings_tab.sync_window()
        self.unsetCursor()
        self.toast(tr("toast_locked") if self.locked else tr("toast_unlocked"))

    def set_on_top(self, on):
        self.s["always_on_top"] = bool(on)
        self.settings.save()
        self.titlebar.pin_btn.setChecked(bool(on))
        self.settings_tab.sync_window()
        geo = self.geometry()
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(on))
        self.setGeometry(geo)
        if was_visible:
            self.show()

    def set_opacity(self, v):
        self.s["opacity"] = float(v)
        self.setWindowOpacity(float(v))
        self.settings.save()

    def toggle_max(self):
        if self.locked:
            return
        self.showNormal() if self.isMaximized() else self.showMaximized()
        self.s["maximized"] = self.isMaximized()
        self.update()

    def _save_geometry(self):
        if not self.isMaximized():
            g = self.geometry()
            self.s["geometry"] = [g.x(), g.y(), g.width(), g.height()]
            self.settings.save()

    def moveEvent(self, e):
        self._geo_timer.start(500)
        super().moveEvent(e)

    def resizeEvent(self, e):
        self._geo_timer.start(500)
        super().resizeEvent(e)

    # ------------------------------------------------------------ painting: rounded NBI frame
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        rad = 0 if self.isMaximized() else RADIUS
        path = QPainterPath()
        path.addRoundedRect(r, rad, rad)
        p.fillPath(path, QColor(BG))
        p.save()
        p.setClipPath(path)
        g = QLinearGradient(r.left(), 0, r.right(), 0)
        g.setColorAt(0, QColor(PURPLE))
        g.setColorAt(1, QColor(INDIGO))
        p.fillRect(QRectF(r.left(), r.top(), r.width(), BAR_H), g)
        p.setPen(QPen(QColor(PURPLE_HI), 1))
        p.drawLine(int(r.left()), int(r.top() + BAR_H), int(r.right()), int(r.top() + BAR_H))
        p.setPen(QPen(QColor(TINT), 2))
        p.drawLine(int(r.left() + RADIUS), int(r.top() + BAR_H + 2), int(r.left() + r.width() * 0.4), int(r.top() + BAR_H + 2))
        p.restore()
        p.setPen(QPen(QColor(PURPLE_HI), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

    # ------------------------------------------------------------ edge resizing
    def _edges_at(self, pos):
        e = Qt.Edge(0)
        if pos.x() <= EDGE:
            e |= Qt.Edge.LeftEdge
        if pos.x() >= self.width() - EDGE:
            e |= Qt.Edge.RightEdge
        if pos.y() <= EDGE:
            e |= Qt.Edge.TopEdge
        if pos.y() >= self.height() - EDGE:
            e |= Qt.Edge.BottomEdge
        return e

    def mouseMoveEvent(self, ev):
        if self.locked or self.isMaximized():
            self.unsetCursor()
            return
        e = self._edges_at(ev.position().toPoint())
        L, R, T, B = Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.TopEdge, Qt.Edge.BottomEdge
        if e in (L | T, R | B):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif e in (R | T, L | B):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif e in (L, R):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif e in (T, B):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and not self.locked and not self.isMaximized():
            e = self._edges_at(ev.position().toPoint())
            if e and self.windowHandle():
                self.windowHandle().startSystemResize(e)

    # ------------------------------------------------------------ helpers used by the tabs
    def toast(self, text, ms=1800):
        if self._toast is None:
            self._toast = QLabel(self)
            self._toast.setStyleSheet(f"background:{INDIGO};border:1px solid {TINT};border-radius:10px;"
                                      "padding:8px 14px;color:white;font-weight:bold;")
            self._toast.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._toast.setText(text)
        self._toast.adjustSize()
        self._toast.move((self.width() - self._toast.width()) // 2, self.height() - self._toast.height() - 26)
        self._toast.show()
        self._toast.raise_()
        QTimer.singleShot(ms, self._toast.hide)

    def alert(self, title, text):
        """Sound + always-on-top popup (used by timers and alarms)."""
        play_alarm()
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(f"<h3>{title}</h3><p>{text}</p>")
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.setModal(False)
        box.show()

    # ------------------------------------------------------------ updates
    def check_updates(self, manual=True):
        run_async(updater.fetch_latest, lambda r, e: self._on_update_info(r, e, manual))

    def _on_update_info(self, rel, err, manual):
        if err or not rel:
            if manual:
                self.toast(tr("upd_error"))
            return
        if not updater.is_newer(rel["version"]):
            if manual:
                self.toast(tr("upd_latest", v=VERSION))
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("upd_title"))
        box.setText(tr("upd_available", new=rel["version"].lstrip("vV"), cur=VERSION))
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        if not (updater.can_self_update() and rel["asset_url"]):
            QDesktopServices.openUrl(QUrl(rel["url"]))
            return
        dlg = QProgressDialog(tr("upd_downloading"), "", 0, 100, self)
        dlg.setCancelButton(None)
        dlg.setWindowTitle(tr("upd_title"))
        dlg.setMinimumDuration(0)
        self._upd = updater.UpdateWorker(rel["asset_url"], rel["asset_name"])
        self._upd.progress.connect(dlg.setValue)
        self._upd.failed.connect(lambda m: (dlg.close(), self.toast(tr("upd_error"))))
        self._upd.done.connect(lambda path: self._apply_update(dlg, path))
        self._upd.start()

    def _apply_update(self, dlg, path):
        dlg.close()
        self.close_threads()
        if updater.apply_update(path):
            QApplication.quit()

    # ------------------------------------------------------------ closing
    def close_threads(self):
        for _, w in self.tabs:
            fn = getattr(w, "shutdown", None)
            if fn:
                fn()

    def closeEvent(self, e):
        self._save_geometry()
        self.s["maximized"] = self.isMaximized()
        self.settings.save()
        self.close_threads()
        super().closeEvent(e)
        QApplication.quit()
