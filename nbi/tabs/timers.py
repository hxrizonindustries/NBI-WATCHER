import time
import uuid
from datetime import datetime, timezone

from PySide6.QtCore import QTime, Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox,
                               QTabWidget, QTimeEdit, QVBoxLayout, QWidget)

from ..i18n import tr
from ..store import JsonStore


def fmt(sec):
    sec = max(0, int(round(sec)))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def new_id():
    return uuid.uuid4().hex[:8]


# ------------------------------------------------------------------ dialogs
class TimerDialog(QDialog):
    def __init__(self, parent, t=None):
        super().__init__(parent)
        self.setWindowTitle(tr("tm_timer"))
        t = t or {"name": "", "seconds": 300, "repeat": False, "notify": True}
        f = QFormLayout(self)
        self.name = QLineEdit(t["name"])
        self.h, self.m, self.s = QSpinBox(), QSpinBox(), QSpinBox()
        self.h.setRange(0, 999)
        self.m.setRange(0, 59)
        self.s.setRange(0, 59)
        sec = int(t["seconds"])
        self.h.setValue(sec // 3600)
        self.m.setValue(sec % 3600 // 60)
        self.s.setValue(sec % 60)
        hms = QHBoxLayout()
        for w, suf in ((self.h, "h"), (self.m, "m"), (self.s, "s")):
            w.setSuffix(" " + suf)
            hms.addWidget(w)
        self.repeat = QCheckBox(tr("tm_repeat"))
        self.repeat.setChecked(t.get("repeat", False))
        self.notify = QCheckBox(tr("tm_notify"))
        self.notify.setChecked(t.get("notify", True))
        f.addRow(tr("tm_name"), self.name)
        f.addRow(tr("tm_duration"), hms)
        f.addRow(self.repeat)
        f.addRow(self.notify)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def data(self):
        secs = self.h.value() * 3600 + self.m.value() * 60 + self.s.value()
        return {"name": self.name.text().strip() or tr("tm_timer"), "seconds": max(1, secs),
                "repeat": self.repeat.isChecked(), "notify": self.notify.isChecked()}


class AlarmDialog(QDialog):
    def __init__(self, parent, a=None):
        super().__init__(parent)
        self.setWindowTitle(tr("tm_alarm"))
        a = a or {"label": "", "time": "12:00", "utc": False, "days": [], "notify": True}
        f = QFormLayout(self)
        self.label = QLineEdit(a["label"])
        self.time = QTimeEdit(QTime.fromString(a["time"], "HH:mm"))
        self.time.setDisplayFormat("HH:mm")
        self.zone = QComboBox()
        self.zone.addItem(tr("tm_local"), False)
        self.zone.addItem(tr("tm_eve"), True)
        self.zone.setCurrentIndex(1 if a["utc"] else 0)
        self.days = []
        dl = QHBoxLayout()
        for i in range(7):
            c = QCheckBox(tr(f"day{i}"))
            c.setChecked(i in a["days"])
            self.days.append(c)
            dl.addWidget(c)
        self.notify = QCheckBox(tr("tm_notify"))
        self.notify.setChecked(a.get("notify", True))
        f.addRow(tr("tm_name"), self.label)
        f.addRow(tr("tm_time"), self.time)
        f.addRow(tr("tm_zone"), self.zone)
        f.addRow(tr("tm_days"), dl)
        f.addRow(QLabel(tr("tm_days_hint")))
        f.addRow(self.notify)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def data(self):
        return {"label": self.label.text().strip() or tr("tm_alarm"), "time": self.time.time().toString("HH:mm"),
                "utc": bool(self.zone.currentData()), "days": [i for i, c in enumerate(self.days) if c.isChecked()],
                "notify": self.notify.isChecked()}


# ------------------------------------------------------------------ rows
class TimerRow(QFrame):
    toggle = Signal(str)
    reset = Signal(str)
    edit = Signal(str)
    remove = Signal(str)

    def __init__(self, t):
        super().__init__()
        self.setObjectName("card")
        self.tid = t["id"]
        g = QGridLayout(self)
        g.setContentsMargins(14, 10, 14, 10)
        self.name = QLabel(t["name"] + ("  ↻" if t.get("repeat") else ""))
        self.name.setObjectName("tint")
        self.time = QLabel(fmt(t["seconds"]))
        self.time.setObjectName("clockSmall")
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.b_go = QPushButton(tr("tm_start"))
        self.b_go.setObjectName("primary")
        b_reset, b_edit, b_del = QPushButton(tr("tm_reset")), QPushButton(tr("tm_edit")), QPushButton("✕")
        b_del.setObjectName("danger")
        for b in (b_reset, b_edit, b_del):
            b.setObjectName(b.objectName() or "small")
        g.addWidget(self.name, 0, 0)
        g.addWidget(self.time, 0, 1, Qt.AlignmentFlag.AlignRight)
        g.addWidget(self.bar, 1, 0, 1, 2)
        row = QHBoxLayout()
        for b in (self.b_go, b_reset, b_edit):
            row.addWidget(b)
        row.addStretch(1)
        row.addWidget(b_del)
        g.addLayout(row, 2, 0, 1, 2)
        self.b_go.clicked.connect(lambda: self.toggle.emit(self.tid))
        b_reset.clicked.connect(lambda: self.reset.emit(self.tid))
        b_edit.clicked.connect(lambda: self.edit.emit(self.tid))
        b_del.clicked.connect(lambda: self.remove.emit(self.tid))

    def show_state(self, left, total, running):
        self.time.setText(fmt(left))
        self.bar.setValue(int(1000 * (1 - left / total)) if total else 0)
        self.b_go.setText(tr("tm_pause") if running else tr("tm_start"))


class AlarmRow(QFrame):
    toggled = Signal(str, bool)
    edit = Signal(str)
    remove = Signal(str)

    def __init__(self, a):
        super().__init__()
        self.setObjectName("card")
        self.aid = a["id"]
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 10, 14, 10)
        self.chk = QCheckBox()
        self.chk.setChecked(a["enabled"])
        self.chk.toggled.connect(lambda v: self.toggled.emit(self.aid, v))
        t = QLabel(a["time"])
        t.setObjectName("clockSmall")
        zone = tr("tm_eve_short") if a["utc"] else tr("tm_local_short")
        days = ", ".join(tr(f"day{i}") for i in a["days"]) if a["days"] else tr("tm_once")
        lbl = QLabel(f"<b>{a['label']}</b><br><span style='color:#9d8aa8'>{zone} · {days}</span>")
        b_edit, b_del = QPushButton(tr("tm_edit")), QPushButton("✕")
        b_edit.setObjectName("small")
        b_del.setObjectName("danger")
        b_edit.clicked.connect(lambda: self.edit.emit(self.aid))
        b_del.clicked.connect(lambda: self.remove.emit(self.aid))
        for w in (self.chk, t, lbl):
            h.addWidget(w)
        h.addStretch(1)
        h.addWidget(b_edit)
        h.addWidget(b_del)


def _scroll(inner_layout):
    box = QWidget()
    box.setLayout(inner_layout)
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setWidget(box)
    sc.viewport().setAutoFillBackground(False)
    box.setObjectName("tbox")
    sc.setStyleSheet("QScrollArea {background: transparent; border: none;} #tbox {background: transparent;}")
    return sc


# ------------------------------------------------------------------ tab
class TimersTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.store = JsonStore("timers", {"timers": [], "alarms": []})
        self.rt = {}                 # runtime state per timer id: {"running", "end", "left"}
        self.rows = {}
        self._last_sec = 0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        self.sub = QTabWidget()
        lay.addWidget(self.sub)

        tp = QWidget()
        tl = QVBoxLayout(tp)
        self.b_new_t = QPushButton()
        self.b_new_t.setObjectName("primary")
        self.t_layout = QVBoxLayout()
        self.t_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        tl.addWidget(self.b_new_t)
        tl.addWidget(_scroll(self.t_layout), 1)
        self.sub.addTab(tp, "")

        ap = QWidget()
        al = QVBoxLayout(ap)
        self.b_new_a = QPushButton()
        self.b_new_a.setObjectName("primary")
        self.a_layout = QVBoxLayout()
        self.a_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        al.addWidget(self.b_new_a)
        al.addWidget(_scroll(self.a_layout), 1)
        self.sub.addTab(ap, "")

        self.b_new_t.clicked.connect(self.add_timer)
        self.b_new_a.clicked.connect(self.add_alarm)
        self.ticker = QTimer(self)
        self.ticker.timeout.connect(self._tick)
        self.ticker.start(200)

    def retranslate(self):
        self.sub.setTabText(0, tr("tm_timers"))
        self.sub.setTabText(1, tr("tm_alarms"))
        self.b_new_t.setText(tr("tm_new_timer"))
        self.b_new_a.setText(tr("tm_new_alarm"))
        self.rebuild_timers()
        self.rebuild_alarms()

    def running_count(self):
        return sum(1 for s in self.rt.values() if s["running"])

    @staticmethod
    def _clear(layout):
        while layout.count():
            w = layout.takeAt(0).widget()
            if w:
                w.deleteLater()

    # ---- timers
    def rebuild_timers(self):
        self._clear(self.t_layout)
        self.rows = {}
        for t in self.store.data["timers"]:
            r = TimerRow(t)
            r.toggle.connect(self.toggle_timer)
            r.reset.connect(self.reset_timer)
            r.edit.connect(self.edit_timer)
            r.remove.connect(self.remove_timer)
            self.rows[t["id"]] = r
            self.t_layout.addWidget(r)
            self._paint(t)

    def _find(self, tid):
        return next((t for t in self.store.data["timers"] if t["id"] == tid), None)

    def _paint(self, t):
        st = self.rt.get(t["id"])
        row = self.rows.get(t["id"])
        if not row:
            return
        if st and st["running"]:
            row.show_state(st["end"] - time.time(), t["seconds"], True)
        elif st:
            row.show_state(st["left"], t["seconds"], False)
        else:
            row.show_state(t["seconds"], t["seconds"], False)

    def add_timer(self):
        d = TimerDialog(self)
        if d.exec():
            self.store.data["timers"].append({"id": new_id(), **d.data()})
            self.store.save()
            self.rebuild_timers()

    def edit_timer(self, tid):
        t = self._find(tid)
        d = TimerDialog(self, t)
        if t and d.exec():
            t.update(d.data())
            self.rt.pop(tid, None)
            self.store.save()
            self.rebuild_timers()

    def remove_timer(self, tid):
        self.store.data["timers"] = [t for t in self.store.data["timers"] if t["id"] != tid]
        self.rt.pop(tid, None)
        self.store.save()
        self.rebuild_timers()

    def toggle_timer(self, tid):
        t = self._find(tid)
        if not t:
            return
        st = self.rt.get(tid)
        now = time.time()
        if st and st["running"]:                                  # pause
            st["left"] = max(0, st["end"] - now)
            st["running"] = False
        else:                                                     # start / resume
            left = st["left"] if st and st["left"] > 0 else t["seconds"]
            self.rt[tid] = {"running": True, "end": now + left, "left": left}
        self._paint(t)

    def reset_timer(self, tid):
        self.rt.pop(tid, None)
        t = self._find(tid)
        if t:
            self._paint(t)

    def _fire_timer(self, t, st):
        if t.get("repeat"):
            st["end"] = time.time() + t["seconds"]
        else:
            st["running"] = False
            st["left"] = t["seconds"]
        self.shell.alert(tr("tm_done_title"), t["name"])
        if t.get("notify") and self.shell.s["notify"].get("timers", True):
            self.shell.notifier.send_async(tr("tm_done_title"), t["name"], "alarm_clock")

    # ---- alarms
    def rebuild_alarms(self):
        self._clear(self.a_layout)
        for a in self.store.data["alarms"]:
            r = AlarmRow(a)
            r.toggled.connect(self._alarm_enabled)
            r.edit.connect(self.edit_alarm)
            r.remove.connect(self.remove_alarm)
            self.a_layout.addWidget(r)

    def _alarm(self, aid):
        return next((a for a in self.store.data["alarms"] if a["id"] == aid), None)

    def add_alarm(self):
        d = AlarmDialog(self)
        if d.exec():
            self.store.data["alarms"].append({"id": new_id(), "enabled": True, "last": "", **d.data()})
            self.store.save()
            self.rebuild_alarms()

    def edit_alarm(self, aid):
        a = self._alarm(aid)
        d = AlarmDialog(self, a)
        if a and d.exec():
            a.update(d.data())
            a["last"] = ""
            self.store.save()
            self.rebuild_alarms()

    def remove_alarm(self, aid):
        self.store.data["alarms"] = [a for a in self.store.data["alarms"] if a["id"] != aid]
        self.store.save()
        self.rebuild_alarms()

    def _alarm_enabled(self, aid, v):
        a = self._alarm(aid)
        if a:
            a["enabled"] = v
            self.store.save()

    def _check_alarms(self):
        now_l, now_u = datetime.now(), datetime.now(timezone.utc)
        changed = False
        for a in self.store.data["alarms"]:
            if not a["enabled"]:
                continue
            n = now_u if a["utc"] else now_l
            stamp = n.strftime("%Y-%m-%d %H:%M")
            if n.strftime("%H:%M") == a["time"] and a.get("last") != stamp and (not a["days"] or n.weekday() in a["days"]):
                a["last"] = stamp
                if not a["days"]:
                    a["enabled"] = False
                changed = True
                self.shell.alert(tr("tm_alarm_title"), a["label"])
                if a.get("notify") and self.shell.s["notify"].get("alarms", True):
                    self.shell.notifier.send_async(tr("tm_alarm_title"), a["label"], "bell")
        if changed:
            self.store.save()
            self.rebuild_alarms()

    # ---- ticking
    def _tick(self):
        now = time.time()
        for t in self.store.data["timers"]:
            st = self.rt.get(t["id"])
            if st and st["running"]:
                if st["end"] - now <= 0:
                    self._fire_timer(t, st)
                self._paint(t)
        if int(now) != self._last_sec:
            self._last_sec = int(now)
            self._check_alarms()
