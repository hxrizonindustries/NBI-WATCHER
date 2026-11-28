import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget)

from .. import VERSION
from ..constants import GITHUB_REPO
from ..i18n import LANGS, tr
from ..paths import data_dir


class SettingsTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.s = shell.s
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 4, 10, 4)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.viewport().setAutoFillBackground(False)
        sc.setStyleSheet("QScrollArea {background: transparent; border: none;} #sbox {background: transparent;}")
        box = QWidget()
        box.setObjectName("sbox")
        lay = QVBoxLayout(box)
        sc.setWidget(box)
        outer.addWidget(sc)

        # language
        self.g_lang = QGroupBox()
        f = QFormLayout(self.g_lang)
        self.lang = QComboBox()
        for code, name in LANGS.items():
            self.lang.addItem(name, code)
        self.lang.setCurrentIndex(max(0, self.lang.findData(self.s["lang"])))
        self.lbl_lang = QLabel()
        f.addRow(self.lbl_lang, self.lang)
        lay.addWidget(self.g_lang)

        # ntfy
        self.g_ntfy = QGroupBox()
        f = QFormLayout(self.g_ntfy)
        self.fields = {}
        self.lbls = {}
        for key in ("server", "topic", "token", "icon_url"):
            e = QLineEdit(str(self.s[key]))
            if key == "token":
                e.setEchoMode(QLineEdit.EchoMode.Password)
            e.textChanged.connect(lambda v, k=key: self._set(k, v.strip()))
            self.fields[key] = e
            self.lbls[key] = QLabel()
            f.addRow(self.lbls[key], e)
        row = QHBoxLayout()
        self.b_test = QPushButton()
        self.test_status = QLabel()
        self.test_status.setObjectName("muted")
        self.test_status.setWordWrap(True)
        row.addWidget(self.b_test)
        row.addWidget(self.test_status, 1)
        f.addRow(row)
        lay.addWidget(self.g_ntfy)

        # which events notify
        self.g_events = QGroupBox()
        el = QVBoxLayout(self.g_events)
        self.ev = {}
        for key in ("dscan", "cargo", "timers", "alarms"):
            cb = QCheckBox()
            cb.setChecked(bool(self.s["notify"].get(key, True)))
            cb.toggled.connect(lambda v, k=key: self._set_notify(k, v))
            self.ev[key] = cb
            el.addWidget(cb)
        lay.addWidget(self.g_events)

        # window
        self.g_win = QGroupBox()
        wl = QVBoxLayout(self.g_win)
        self.top = QCheckBox()
        self.lock = QCheckBox()
        self.top.toggled.connect(shell.set_on_top)
        self.lock.toggled.connect(shell.set_locked)
        orow = QHBoxLayout()
        self.lbl_op = QLabel()
        self.op = QSlider(Qt.Orientation.Horizontal)
        self.op.setRange(40, 100)
        self.op.setValue(int(float(self.s["opacity"]) * 100))
        self.op.valueChanged.connect(lambda v: shell.set_opacity(v / 100))
        orow.addWidget(self.lbl_op)
        orow.addWidget(self.op, 1)
        wl.addWidget(self.top)
        wl.addWidget(self.lock)
        wl.addLayout(orow)
        lay.addWidget(self.g_win)

        # updates / about
        self.g_upd = QGroupBox()
        ul = QVBoxLayout(self.g_upd)
        self.auto = QCheckBox()
        self.auto.setChecked(bool(self.s["check_updates"]))
        self.auto.toggled.connect(lambda v: self._set("check_updates", v))
        self.ver = QLabel()
        self.ver.setObjectName("muted")
        urow = QHBoxLayout()
        self.b_check = QPushButton()
        self.b_data = QPushButton()
        self.b_site = QPushButton()
        for b in (self.b_check, self.b_data, self.b_site):
            urow.addWidget(b)
        urow.addStretch(1)
        ul.addWidget(self.auto)
        ul.addWidget(self.ver)
        ul.addLayout(urow)
        lay.addWidget(self.g_upd)
        lay.addStretch(1)

        self.lang.currentIndexChanged.connect(lambda: shell.set_language(self.lang.currentData()))
        self.b_test.clicked.connect(self.test)
        self.b_check.clicked.connect(lambda: shell.check_updates(True))
        self.b_data.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_dir()))))
        self.b_site.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{GITHUB_REPO}/releases")))
        self.sync_window()

    def _set(self, k, v):
        self.s[k] = v
        self.shell.settings.save()

    def _set_notify(self, k, v):
        self.s["notify"][k] = v
        self.shell.settings.save()

    def sync_window(self):
        for cb, v in ((self.top, self.s["always_on_top"]), (self.lock, self.s["locked"])):
            cb.blockSignals(True)
            cb.setChecked(bool(v))
            cb.blockSignals(False)

    def retranslate(self):
        self.g_lang.setTitle(tr("st_language"))
        self.lbl_lang.setText(tr("st_language"))
        self.g_ntfy.setTitle(tr("st_ntfy"))
        for k in self.lbls:
            self.lbls[k].setText(tr("st_" + k))
        self.b_test.setText(tr("st_test"))
        self.g_events.setTitle(tr("st_events"))
        for k, cb in self.ev.items():
            cb.setText(tr("ev_" + k))
        self.g_win.setTitle(tr("st_window"))
        self.top.setText(tr("st_on_top"))
        self.lock.setText(tr("st_lock"))
        self.lbl_op.setText(tr("st_opacity"))
        self.g_upd.setTitle(tr("st_updates"))
        self.auto.setText(tr("st_auto_update"))
        self.ver.setText(tr("st_version", v=VERSION, repo=GITHUB_REPO))
        self.b_check.setText(tr("st_check"))
        self.b_data.setText(tr("st_open_data"))
        self.b_site.setText(tr("st_releases"))

    def test(self):
        n = self.shell.notifier
        self.test_status.setText(tr("ntfy_target", url=n.target()))
        self.b_test.setEnabled(False)

        def done(code, err):
            self.b_test.setEnabled(True)
            self.test_status.setText(tr("ntfy_target", url=n.target()) + "\n" +
                                     (tr("test_fail", e=err) if err else tr("test_sent") + f"  (HTTP {code})"))
        n.send_async(tr("n_test_title"), tr("n_test_body"), "white_check_mark", "default", done)
