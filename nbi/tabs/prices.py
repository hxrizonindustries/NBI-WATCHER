from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDoubleSpinBox, QHBoxLayout, QHeaderView, QLabel,
                               QPlainTextEdit, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import market
from ..core.asyncutil import run_async
from ..i18n import tr


class CopyTable(QTableWidget):
    """Table where Ctrl+C copies the selection as tab-separated text (pastes nicely into Excel/Discord)."""

    def keyPressEvent(self, e):
        if e.matches(QKeySequence.StandardKey.Copy):
            rows = {}
            for r in self.selectedRanges():
                for i in range(r.topRow(), r.bottomRow() + 1):
                    rows.setdefault(i, {})
                    for j in range(r.leftColumn(), r.rightColumn() + 1):
                        it = self.item(i, j)
                        rows[i][j] = it.text() if it else ""
            QGuiApplication.clipboard().setText("\n".join("\t".join(rows[i][j] for j in sorted(rows[i])) for i in sorted(rows)))
            return
        super().keyPressEvent(e)


class PricesTab(QWidget):
    COLS = ["col_item", "col_qty", "col_buy", "col_sell", "col_unit", "col_total"]

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.c = shell.s["prices"]
        self.rows = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)

        split = QSplitter(Qt.Orientation.Vertical)
        self.paste = QPlainTextEdit()
        split.addWidget(self.paste)
        self.table = CopyTable(0, len(self.COLS))
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.cellDoubleClicked.connect(self._copy_cell)
        split.addWidget(self.table)
        split.setStretchFactor(1, 3)
        split.setSizes([130, 330])

        ctl = QHBoxLayout()
        self.hub = QComboBox()
        for k, (name, _) in market.HUBS.items():
            self.hub.addItem(name, k)
        self.hub.setCurrentIndex(max(0, self.hub.findData(self.c["hub"])))
        self.basis = QComboBox()
        self.pct = QDoubleSpinBox()
        self.pct.setRange(1, 500)
        self.pct.setDecimals(1)
        self.pct.setSuffix(" %")
        self.pct.setValue(float(self.c["percent"]))
        self.b_go = QPushButton()
        self.b_go.setObjectName("primary")
        self.b_clear = QPushButton()
        for w in (self.hub, self.basis, self.pct):
            ctl.addWidget(w)
        ctl.addStretch(1)
        ctl.addWidget(self.b_clear)
        ctl.addWidget(self.b_go)

        tot = QHBoxLayout()
        self.lbl = {k: QLabel() for k in ("buy", "sell", "used")}
        self.cp = {k: QPushButton() for k in ("buy", "sell", "used")}
        for k in ("used", "sell", "buy"):
            self.lbl[k].setObjectName("mono")
            self.cp[k].setObjectName("small")
            tot.addWidget(self.lbl[k])
            tot.addWidget(self.cp[k])
            tot.addSpacing(10)
        tot.addStretch(1)
        self.b_table = QPushButton()
        tot.addWidget(self.b_table)
        self.status = QLabel()
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)

        lay.addLayout(ctl)
        lay.addWidget(split, 1)
        lay.addLayout(tot)
        lay.addWidget(self.status)

        self.b_go.clicked.connect(self.run)
        self.b_clear.clicked.connect(self.clear)
        self.b_table.clicked.connect(self.copy_table)
        for k in self.cp:
            self.cp[k].clicked.connect(lambda _=False, key=k: self.copy_total(key))
        self.hub.currentIndexChanged.connect(self._save)
        self.basis.currentIndexChanged.connect(self._basis_changed)
        self.pct.valueChanged.connect(self._basis_changed)
        self._totals = {"buy": 0.0, "sell": 0.0, "used": 0.0}

    def _save(self):
        self.c["hub"] = self.hub.currentData()
        self.c["basis"] = self.basis.currentData()
        self.c["percent"] = self.pct.value()
        self.shell.settings.save()

    def _basis_changed(self):
        self._save()
        self.refresh()

    def retranslate(self):
        self.paste.setPlaceholderText(tr("pr_placeholder"))
        cur = self.c["basis"]
        self.basis.blockSignals(True)
        self.basis.clear()
        for b in market.BASES:
            self.basis.addItem(tr("basis_" + b), b)
        self.basis.setCurrentIndex(max(0, self.basis.findData(cur)))
        self.basis.blockSignals(False)
        self.b_go.setText(tr("pr_go"))
        self.b_clear.setText(tr("pr_clear"))
        self.b_table.setText(tr("pr_copy_table"))
        for k in self.cp:
            self.cp[k].setText(tr("pr_copy"))
        self.table.setHorizontalHeaderLabels([tr(c) for c in self.COLS])
        self.refresh()

    # ---- fetching
    def run(self):
        text = self.paste.toPlainText().strip()
        if not text:
            return
        self.b_go.setEnabled(False)
        self.status.setText(tr("pr_loading"))
        hub = self.hub.currentData()

        def done(res, err):
            self.b_go.setEnabled(True)
            if err:
                self.status.setText(tr("pr_error", e=err))
                return
            self.rows = res["rows"]
            miss = res["missing"]
            self.status.setText(tr("pr_missing", n=len(miss), names=", ".join(miss[:8])) if miss
                                else tr("pr_ok", n=len(self.rows), hub=market.HUBS[hub][0]))
            self.refresh()
        run_async(lambda: market.appraise(text, hub), done)

    def clear(self):
        self.paste.clear()
        self.rows = []
        self.status.setText("")
        self.refresh()

    # ---- table
    def refresh(self):
        basis, pct = self.basis.currentData() or "sell", self.pct.value()
        t = self.table
        t.setRowCount(len(self.rows))
        tb = ts = tu = 0.0
        for i, r in enumerate(self.rows):
            unit = market.unit_price(r, basis, pct)
            vals = [(r["name"], r["name"]), (f"{r['qty']:,}", r["qty"]), (f"{r['buy_max']:,.2f}", r["buy_max"]),
                    (f"{r['sell_min']:,.2f}", r["sell_min"]), (f"{unit:,.2f}", unit), (f"{unit * r['qty']:,.2f}", unit * r["qty"])]
            for j, (txt, raw) in enumerate(vals):
                it = QTableWidgetItem(txt)
                it.setData(Qt.ItemDataRole.UserRole, raw)
                if j:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                t.setItem(i, j, it)
            tb += r["buy_max"] * r["qty"] * pct / 100
            ts += r["sell_min"] * r["qty"] * pct / 100
            tu += unit * r["qty"]
        self._totals = {"buy": tb, "sell": ts, "used": tu}
        self.lbl["used"].setText(tr("pr_total", v=f"{tu:,.2f}"))
        self.lbl["sell"].setText(tr("pr_total_sell", v=f"{ts:,.2f}"))
        self.lbl["buy"].setText(tr("pr_total_buy", v=f"{tb:,.2f}"))

    # ---- copying
    def _clip(self, text, what):
        QGuiApplication.clipboard().setText(text)
        self.shell.toast(tr("copied", what=what))

    def _copy_cell(self, row, col):
        it = self.table.item(row, col)
        if it:
            raw = it.data(Qt.ItemDataRole.UserRole)
            self._clip(f"{raw:.2f}" if isinstance(raw, float) else str(raw), it.text())

    def copy_total(self, key):
        self._clip(f"{self._totals[key]:.2f}", f"{self._totals[key]:,.2f}")

    def copy_table(self):
        head = "\t".join(tr(c) for c in self.COLS)
        lines = ["\t".join(self.table.item(i, j).text() for j in range(self.table.columnCount()))
                 for i in range(self.table.rowCount())]
        lines.append("\t".join(["TOTAL", "", "", "", "", f"{self._totals['used']:,.2f}"]))
        self._clip("\n".join([head] + lines), tr("col_item"))
