import os
import random
import time

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton,
                               QRadioButton, QSpinBox, QVBoxLayout, QWidget)

from ..core import clicker_engine
from ..core.hotkey import HOTKEYS, create_hotkey
from ..i18n import tr
from ..theme import OFF, OK
from ..widgets import Led


class ClickThread(QThread):
    count = Signal(int)
    nxt = Signal(float)

    def __init__(self, base, rand, off, buttons, double, repeat_n):
        super().__init__()
        self.base, self.rand, self.off = base, rand, off
        self.buttons, self.double, self.repeat_n = buttons, double, repeat_n
        self._on = True

    def stop(self):
        self._on = False

    def run(self):
        n = 0
        while self._on:
            delay = self.base + (random.uniform(-self.off, self.off) if self.rand else 0)
            delay = max(0.01, delay)
            end = time.monotonic() + delay
            tick = 0
            while self._on and time.monotonic() < end:
                tick += 1
                if tick % 2 == 0:
                    self.nxt.emit(end - time.monotonic())
                self.msleep(50)
            if not self._on:
                break
            clicker_engine.click(self.buttons, self.double)
            n += 1
            self.count.emit(n)
            if self.repeat_n and n >= self.repeat_n:
                break


class ClickerTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.c = shell.s["clicker"]
        self.thread = None
        self.hotkey = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(8)
        self.warn = QLabel()
        self.warn.setObjectName("warn")
        self.warn.setWordWrap(True)
        lay.addWidget(self.warn)

        # interval
        self.g_int = QGroupBox()
        g = QGridLayout(self.g_int)
        self.cps = QLabel()
        self.cps.setObjectName("tint")
        g.addWidget(self.cps, 0, 0, 1, 8)
        self.sp = {}
        for col, (key, suffix_key, hi) in enumerate((("h", "unit_h", 999), ("m", "unit_m", 59), ("s", "unit_s", 59), ("ms", "unit_ms", 999))):
            sp = QSpinBox()
            sp.setRange(0, hi)
            sp.setValue(int(self.c[key]))
            sp.valueChanged.connect(lambda v, k=key: self._set(k, v))
            self.sp[key] = sp
            lbl = QLabel()
            self.sp[key + "_lbl"] = lbl
            g.addWidget(sp, 1, col * 2)
            g.addWidget(lbl, 1, col * 2 + 1)
        self.rand = QCheckBox()
        self.rand.setChecked(bool(self.c["rand"]))
        self.rand.toggled.connect(lambda v: self._set("rand", v))
        self.rs = QSpinBox()
        self.rs.setRange(0, 3600)
        self.rs.setValue(int(self.c["rand_s"]))
        self.rs.valueChanged.connect(lambda v: self._set("rand_s", v))
        self.rms = QSpinBox()
        self.rms.setRange(0, 999)
        self.rms.setValue(int(self.c["rand_ms"]))
        self.rms.valueChanged.connect(lambda v: self._set("rand_ms", v))
        self.lbl_rs, self.lbl_rms = QLabel(), QLabel()
        g.addWidget(self.rand, 2, 0, 1, 2)
        g.addWidget(self.rs, 2, 2)
        g.addWidget(self.lbl_rs, 2, 3)
        g.addWidget(self.rms, 2, 4)
        g.addWidget(self.lbl_rms, 2, 5)
        lay.addWidget(self.g_int)

        # click options
        self.g_opt = QGroupBox()
        o = QVBoxLayout(self.g_opt)
        row = QHBoxLayout()
        self.chk = {}
        for b in clicker_engine.BUTTONS:
            cb = QCheckBox()
            cb.setChecked(b in self.c["buttons"])
            cb.toggled.connect(self._buttons_changed)
            self.chk[b] = cb
            row.addWidget(cb)
        row.addStretch(1)
        o.addLayout(row)
        r2 = QHBoxLayout()
        self.lbl_type = QLabel()
        self.type = QComboBox()
        self.type.currentIndexChanged.connect(lambda i: self._set("double", bool(i)))
        r2.addWidget(self.lbl_type)
        r2.addWidget(self.type)
        r2.addStretch(1)
        o.addLayout(r2)
        lay.addWidget(self.g_opt)

        # repeat
        self.g_rep = QGroupBox()
        rl = QHBoxLayout(self.g_rep)
        self.r_n = QRadioButton()
        self.n = QSpinBox()
        self.n.setRange(1, 1_000_000)
        self.n.setValue(max(1, int(self.c["repeat_n"] or 1)))
        self.n.valueChanged.connect(self._repeat_changed)
        self.lbl_times = QLabel()
        self.r_inf = QRadioButton()
        (self.r_n if self.c["repeat_n"] else self.r_inf).setChecked(True)
        self.r_n.toggled.connect(self._repeat_changed)
        rl.addWidget(self.r_n)
        rl.addWidget(self.n)
        rl.addWidget(self.lbl_times)
        rl.addSpacing(20)
        rl.addWidget(self.r_inf)
        rl.addStretch(1)
        lay.addWidget(self.g_rep)

        # start bar
        bar = QHBoxLayout()
        self.lbl_key = QLabel()
        self.key = QComboBox()
        self.key.addItems(HOTKEYS)
        self.key.setCurrentText(self.c["hotkey"] if self.c["hotkey"] in HOTKEYS else "F6")
        self.key.currentTextChanged.connect(self._hotkey_changed)
        self.btn = QPushButton()
        self.btn.setMinimumHeight(40)
        bar.addWidget(self.btn, 1)
        bar.addWidget(self.lbl_key)
        bar.addWidget(self.key)
        lay.addLayout(bar)
        st = QHBoxLayout()
        self.led = Led()
        self.status = QLabel()
        self.status.setObjectName("mono")
        st.addWidget(self.led)
        st.addWidget(self.status, 1)
        lay.addLayout(st)
        lay.addStretch(1)

        self.btn.clicked.connect(self.toggle)
        for sp in ("h", "m", "s", "ms"):
            self.sp[sp].valueChanged.connect(self._update_cps)
        self._hotkey_changed(self.key.currentText())

    # ---- settings plumbing
    def _set(self, k, v):
        self.c[k] = v
        self.shell.settings.save()

    def _buttons_changed(self):
        self.c["buttons"] = [b for b, cb in self.chk.items() if cb.isChecked()]
        self.shell.settings.save()

    def _repeat_changed(self):
        self.c["repeat_n"] = self.n.value() if self.r_n.isChecked() else 0
        self.shell.settings.save()

    def _base(self):
        return self.sp["h"].value() * 3600 + self.sp["m"].value() * 60 + self.sp["s"].value() + self.sp["ms"].value() / 1000

    def _update_cps(self):
        b = max(self._base(), 0.001)
        self.cps.setText(tr("ck_interval", cps=f"{1 / b:.2f}"))

    def _hotkey_changed(self, name):
        self._set("hotkey", name)
        if self.hotkey:
            self.hotkey.stop()
            self.hotkey = None
        self.hotkey = create_hotkey(name)
        if self.hotkey:
            try:
                self.hotkey.triggered.connect(self.toggle)
                self.hotkey.start()
            except Exception:          # e.g. Wayland / no X server on Linux
                self.hotkey = None

    def retranslate(self):
        self.warn.setText(tr("ck_warning"))
        self.g_int.setTitle(tr("ck_g_interval"))
        self.g_opt.setTitle(tr("ck_g_options"))
        self.g_rep.setTitle(tr("ck_g_repeat"))
        for key in ("h", "m", "s", "ms"):
            self.sp[key + "_lbl"].setText(tr("unit_" + key))
        self.rand.setText(tr("ck_random"))
        self.lbl_rs.setText(tr("unit_s"))
        self.lbl_rms.setText(tr("unit_ms"))
        for b, cb in self.chk.items():
            cb.setText(tr("btn_" + b))
        self.lbl_type.setText(tr("ck_type"))
        cur = self.type.currentIndex() if self.type.count() else int(bool(self.c["double"]))
        self.type.blockSignals(True)
        self.type.clear()
        self.type.addItems([tr("ck_single"), tr("ck_double")])
        self.type.setCurrentIndex(cur)
        self.type.blockSignals(False)
        self.r_n.setText(tr("ck_repeat_n"))
        self.lbl_times.setText(tr("ck_times"))
        self.r_inf.setText(tr("ck_repeat_inf"))
        self.lbl_key.setText(tr("ck_hotkey"))
        self._update_cps()
        self._refresh()

    # ---- run
    def is_running(self):
        return bool(self.thread and self.thread.isRunning() and self.thread._on)

    def _refresh(self):
        run = self.is_running()
        self.btn.setText(tr("stop") if run else tr("start"))
        self.btn.setObjectName("stop" if run else "primary")
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)
        self.led.set_color(OK if run else OFF)
        if not run:
            self.status.setText(tr("idle") + ("" if self.hotkey else "  ·  " + tr("ck_nohotkey")))

    def toggle(self):
        if self.is_running():
            self.thread.stop()
            return
        if self.thread and self.thread.isRunning():
            return
        buttons = [b for b in clicker_engine.BUTTONS if self.chk[b].isChecked()]
        if not buttons:
            self.status.setText(tr("ck_pick_button"))
            return
        off = self.rs.value() + self.rms.value() / 1000
        self.thread = ClickThread(max(0.01, self._base()), self.rand.isChecked(), off, buttons,
                                  self.type.currentIndex() == 1, self.n.value() if self.r_n.isChecked() else 0)
        self.thread.count.connect(lambda n: self.status.setText(tr("ck_clicks", n=n)))
        self.thread.nxt.connect(lambda s: self.status.setText(tr("ck_next", s=f"{s:.1f}")))
        self.thread.finished.connect(self._refresh)
        self.thread.start()
        self._refresh()

    def shutdown(self):
        if self.hotkey:
            self.hotkey.stop()
            self.hotkey = None
        if self.thread and self.thread.isRunning():
            self.thread.stop()
            self.thread.wait(2000)
