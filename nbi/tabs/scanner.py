import time

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QDoubleSpinBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from ..core import vision
from ..i18n import tr
from ..picker import RegionPicker
from ..theme import OFF, OK
from ..widgets import Led


def region_text(r):
    return tr("not_set") if not r else tr("region_fmt", w=r[2], h=r[3], x=r[0], y=r[1])


class ScanThread(QThread):
    log = Signal(str)
    status = Signal(str)

    def __init__(self, cfg, notify_cfg, notifier):
        super().__init__()
        self.cfg, self.nf, self.notifier = cfg, notify_cfg, notifier
        self._on = True

    def stop(self):
        self._on = False

    def _notify(self, flag, title, msg, tags):
        if not self.nf.get(flag, True):
            return
        try:
            code = self.notifier.send(title, msg, tags)
            self.log.emit(tr("notified", title=title) + f"  (HTTP {code})")
        except Exception as e:  # noqa: BLE001
            self.log.emit(tr("ntfy_err", e=e))

    def run(self):
        cfg = self.cfg
        base, base_list, full_armed = None, None, True
        self.log.emit(tr("started"))
        while self._on:
            status = []
            try:
                if cfg["dscan_region"]:
                    img = vision.grab(cfg["dscan_region"])
                    cur = vision.fingerprint(img)
                    if base is None:
                        base = cur
                        base_list = vision.read_dscan(img) or []
                        self.log.emit(tr("dscan_base", n=len(base_list)))
                    else:
                        d = vision.diff_percent(base, cur)
                        if d >= cfg["sensitivity"]:
                            settled, simg = vision.settle(cfg["dscan_region"], cur, img)   # let the green flash fade
                            d = vision.diff_percent(base, settled)
                            if d >= cfg["sensitivity"]:
                                lst = vision.read_dscan(simg)
                                if lst is None or not lst:
                                    if lst is not None:
                                        self.log.emit(tr("ocr_empty"))
                                    self._notify("dscan", tr("n_changed_title"), tr("n_changed_body"), "eyes")
                                else:
                                    new = vision.new_entries(base_list, lst)
                                    self.log.emit(tr("dscan_read", n=len(lst), new=len(new)))
                                    if new:
                                        shown = [f"• {vision.entry_text(e)}" for e in new[:10]]
                                        if len(new) > 10:
                                            shown.append(tr("n_more", n=len(new) - 10))
                                        self._notify("dscan", tr("n_ships_title", n=len(new)),
                                                     "\n".join(shown), "rotating_light")
                                    else:
                                        self.log.emit(tr("no_new"))
                                    base_list = lst
                                base = settled
                            else:
                                self.log.emit(tr("flash"))
                        status.append(tr("st_dscan", d=f"{d:.2f}%"))
                if cfg["inv_region"]:
                    res = vision.read_inventory(vision.grab(cfg["inv_region"]), cfg["capacity"])
                    if res is None:
                        status.append(tr("st_inv_bad"))
                    else:
                        used, cap = res[0], res[1]
                        pct = used / cap * 100 if cap else 0
                        status.append(tr("st_inv", used=f"{used:,.0f}", cap=f"{cap:,.0f}", pct=f"{pct:.1f}"))
                        if pct >= cfg["full_percent"] and full_armed:
                            self._notify("cargo", tr("n_full_title"),
                                         tr("n_full_body", pct=f"{pct:.1f}", used=f"{used:,.0f}", cap=f"{cap:,.0f}"),
                                         "package")
                            full_armed = False
                        elif pct < cfg["full_percent"] - 10:
                            full_armed = True
            except Exception as e:  # noqa: BLE001
                self.log.emit(tr("err", e=e))
            self.status.emit(" | ".join(status) or tr("running"))
            t_end = time.time() + cfg["interval"]
            while self._on and time.time() < t_end:
                self.msleep(100)
        self.log.emit(tr("stopped"))


class ScannerTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.c = shell.s["scanner"]
        self.thread = None
        self.picker = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(10)

        self.g_dscan = QGroupBox()
        gl = QGridLayout(self.g_dscan)
        self.b_dscan = QPushButton()
        self.l_dscan = QLabel()
        self.l_dscan.setObjectName("mono")
        self.lbl_sens = QLabel()
        self.sens = self._dspin(self.c["sensitivity"], 0.1, 50, 0.1, "sensitivity")
        self.b_test_dscan = QPushButton()
        gl.addWidget(self.b_dscan, 0, 0)
        gl.addWidget(self.l_dscan, 0, 1, 1, 2)
        gl.addWidget(self.lbl_sens, 1, 0)
        gl.addWidget(self.sens, 1, 1)
        gl.addWidget(self.b_test_dscan, 1, 2)
        gl.setColumnStretch(2, 1)
        lay.addWidget(self.g_dscan)

        self.g_cargo = QGroupBox()
        gl = QGridLayout(self.g_cargo)
        self.b_cargo = QPushButton()
        self.l_cargo = QLabel()
        self.l_cargo.setObjectName("mono")
        self.lbl_cap = QLabel()
        self.cap = self._dspin(self.c["capacity"], 0, 10_000_000, 100, "capacity", decimals=0)
        self.lbl_full = QLabel()
        self.full = self._dspin(self.c["full_percent"], 1, 100, 1, "full_percent")
        self.b_test_cargo = QPushButton()
        gl.addWidget(self.b_cargo, 0, 0)
        gl.addWidget(self.l_cargo, 0, 1, 1, 2)
        gl.addWidget(self.lbl_cap, 1, 0)
        gl.addWidget(self.cap, 1, 1)
        gl.addWidget(self.b_test_cargo, 1, 2)
        gl.addWidget(self.lbl_full, 2, 0)
        gl.addWidget(self.full, 2, 1)
        gl.setColumnStretch(2, 1)
        lay.addWidget(self.g_cargo)

        row = QHBoxLayout()
        self.lbl_int = QLabel()
        self.interval = self._dspin(self.c["interval"], 0.5, 60, 0.5, "interval")
        row.addWidget(self.lbl_int)
        row.addWidget(self.interval)
        row.addStretch(1)
        lay.addLayout(row)

        self.btn = QPushButton()
        self.btn.setMinimumHeight(40)
        lay.addWidget(self.btn)
        sr = QHBoxLayout()
        self.led = Led()
        self.status = QLabel()
        self.status.setObjectName("mono")
        sr.addWidget(self.led)
        sr.addWidget(self.status, 1)
        lay.addLayout(sr)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        lay.addWidget(self.log, 1)

        self.b_dscan.clicked.connect(lambda: self.pick("dscan_region", self.l_dscan))
        self.b_cargo.clicked.connect(lambda: self.pick("inv_region", self.l_cargo))
        self.b_test_dscan.clicked.connect(self.test_dscan)
        self.b_test_cargo.clicked.connect(self.test_cargo)
        self.btn.clicked.connect(self.toggle)
        self._refresh_btn()

    def _dspin(self, value, lo, hi, step, key, decimals=1):
        s = QDoubleSpinBox()
        s.setRange(lo, hi)
        s.setSingleStep(step)
        s.setDecimals(decimals)
        s.setValue(float(value))
        s.valueChanged.connect(lambda v: (self.c.__setitem__(key, v), self.shell.settings.save()))
        return s

    def retranslate(self):
        self.g_dscan.setTitle(tr("g_dscan"))
        self.g_cargo.setTitle(tr("g_cargo"))
        self.b_dscan.setText(tr("btn_dscan"))
        self.b_cargo.setText(tr("btn_cargo"))
        self.lbl_sens.setText(tr("sens"))
        self.lbl_cap.setText(tr("capacity"))
        self.lbl_full.setText(tr("full_pct"))
        self.lbl_int.setText(tr("interval"))
        self.b_test_dscan.setText(tr("btn_test_dscan"))
        self.b_test_cargo.setText(tr("btn_test_cargo"))
        self.l_dscan.setText(region_text(self.c["dscan_region"]))
        self.l_cargo.setText(region_text(self.c["inv_region"]))
        self._refresh_btn()
        if not self.is_running():
            self.status.setText(tr("idle"))
        if not vision.ocr_available() and not self.log.toPlainText():
            self.write(tr("no_ocr"))

    def write(self, msg):
        self.log.appendPlainText(f"[{time.strftime('%H:%M:%S')}] {msg}")

    # ---- region selection
    def pick(self, key, label):
        self.shell.hide()
        QTimer.singleShot(300, lambda: self._start_pick(key, label))

    def _start_pick(self, key, label):
        try:
            self.picker = RegionPicker(tr("picker"))
        except Exception as e:  # noqa: BLE001
            self.shell.show()
            self.write(tr("err", e=e))
            return

        def got(r):
            self.c[key] = r
            label.setText(region_text(r))
            self.shell.settings.save()
        self.picker.picked.connect(got)
        self.picker.closed.connect(self.shell.show)
        self.picker.show()

    # ---- tests
    def test_cargo(self):
        if not self.c["inv_region"]:
            return self.write(tr("sel_cargo_first"))
        res = vision.read_inventory(vision.grab(self.c["inv_region"]), self.c["capacity"], debug=True)
        if res is None:
            self.write(tr("inv_unreadable"))
        else:
            self.write(tr("inv_read", used=f"{res[0]:,.0f}", cap=f"{res[1]:,.0f}", samples=res[2][:4]))

    def test_dscan(self):
        if not self.c["dscan_region"]:
            return self.write(tr("sel_dscan_first"))
        from ..paths import data_dir
        img = vision.grab(self.c["dscan_region"])
        img.save(str(data_dir() / "debug_dscan.png"))
        lst = vision.read_dscan(img)
        if lst is None:
            self.write(tr("no_ocr"))
        elif not lst:
            self.write(tr("dscan_none"))
        else:
            self.write(tr("dscan_lines", n=len(lst)))
            for e in lst[:12]:
                self.write(f"   {vision.entry_text(e)}    [{e['raw']}]")

    # ---- start / stop
    def is_running(self):
        return bool(self.thread and self.thread.isRunning() and self.thread._on)

    def _refresh_btn(self):
        run = self.is_running()
        self.btn.setText(tr("stop") if run else tr("start"))
        self.btn.setObjectName("stop" if run else "primary")
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)
        self.led.set_color(OK if run else OFF)

    def toggle(self):
        if self.is_running():
            self.thread.stop()
            self.btn.setEnabled(False)            # re-enabled when the thread has really finished
            return
        if not (self.c["dscan_region"] or self.c["inv_region"]):
            return self.write(tr("need_zone"))
        if not self.shell.s["topic"]:
            self.write(tr("need_topic"))
        self.thread = ScanThread(dict(self.c), dict(self.shell.s["notify"]), self.shell.notifier)
        self.thread.log.connect(self.write)
        self.thread.status.connect(self.status.setText)
        self.thread.finished.connect(self._finished)
        self.thread.start()
        self._refresh_btn()

    def _finished(self):
        self.btn.setEnabled(True)
        self.status.setText(tr("idle"))
        self._refresh_btn()

    def shutdown(self):
        if self.thread and self.thread.isRunning():
            self.thread.stop()
            self.thread.wait(3000)
