from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QMenu, QPushButton, QVBoxLayout, QWidget)

from ..i18n import tr
from ..store import JsonStore

COLORS = {"none": None, "purple": "#c9a3d4", "green": "#7dffc2", "amber": "#ffd166", "red": "#ff6b8b", "blue": "#7aa7ff"}


class TasksTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.store = JsonStore("tasks", {"lists": {"Tasks": []}, "current": "Tasks", "hide_done": False})
        self._loading = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)

        top = QHBoxLayout()
        self.combo = QComboBox()
        self.b_new = QPushButton()
        self.b_ren = QPushButton()
        self.b_del = QPushButton()
        self.b_del.setObjectName("danger")
        top.addWidget(self.combo, 1)
        for b in (self.b_new, self.b_ren, self.b_del):
            b.setObjectName(b.objectName() or "small")
            top.addWidget(b)

        add = QHBoxLayout()
        self.input = QLineEdit()
        self.b_add = QPushButton()
        self.b_add.setObjectName("primary")
        add.addWidget(self.input, 1)
        add.addWidget(self.b_add)

        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        bottom = QHBoxLayout()
        self.counter = QLabel()
        self.counter.setObjectName("muted")
        self.hide_done = QCheckBox()
        self.hide_done.setChecked(bool(self.store.data.get("hide_done")))
        self.b_clear = QPushButton()
        self.b_clear.setObjectName("small")
        bottom.addWidget(self.counter)
        bottom.addStretch(1)
        bottom.addWidget(self.hide_done)
        bottom.addWidget(self.b_clear)

        lay.addLayout(top)
        lay.addLayout(add)
        lay.addWidget(self.list, 1)
        lay.addLayout(bottom)

        self.combo.currentTextChanged.connect(self._switch_list)
        self.b_new.clicked.connect(self.new_list)
        self.b_ren.clicked.connect(self.rename_list)
        self.b_del.clicked.connect(self.delete_list)
        self.b_add.clicked.connect(self.add_task)
        self.input.returnPressed.connect(self.add_task)
        self.list.itemChanged.connect(self._item_changed)
        self.list.model().rowsMoved.connect(lambda *a: self._collect())
        self.list.itemDoubleClicked.connect(self._edit_item)
        self.list.customContextMenuRequested.connect(self._menu)
        self.hide_done.toggled.connect(self._hide_toggled)
        self.b_clear.clicked.connect(self.clear_done)
        self._fill_combo()

    @property
    def cur(self):
        return self.store.data["current"]

    def retranslate(self):
        self.b_new.setText(tr("task_new_list"))
        self.b_ren.setText(tr("task_rename"))
        self.b_del.setText(tr("task_delete_list"))
        self.b_add.setText(tr("task_add"))
        self.input.setPlaceholderText(tr("task_placeholder"))
        self.hide_done.setText(tr("task_hide_done"))
        self.b_clear.setText(tr("task_clear_done"))
        self._update_counter()

    # ---- data <-> list
    def _fill_combo(self):
        self.combo.blockSignals(True)
        self.combo.clear()
        self.combo.addItems(list(self.store.data["lists"].keys()))
        self.combo.setCurrentText(self.cur)
        self.combo.blockSignals(False)
        self._load_items()

    def _switch_list(self, name):
        if name and name in self.store.data["lists"]:
            self.store.data["current"] = name
            self.store.save()
            self._load_items()

    def _make_item(self, t):
        it = QListWidgetItem(t["text"])
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsDragEnabled)
        it.setCheckState(Qt.CheckState.Checked if t.get("done") else Qt.CheckState.Unchecked)
        it.setData(Qt.ItemDataRole.UserRole, t.get("color"))
        self._style(it)
        return it

    def _style(self, it):
        done = it.checkState() == Qt.CheckState.Checked
        col = it.data(Qt.ItemDataRole.UserRole)
        f = it.font()
        f.setStrikeOut(done)
        it.setFont(f)
        it.setForeground(QBrush(QColor("#7d6b86" if done else (col or "#ffffff"))))
        it.setHidden(done and self.hide_done.isChecked())

    def _load_items(self):
        self._loading = True
        self.list.clear()
        for t in self.store.data["lists"][self.cur]:
            self.list.addItem(self._make_item(t))
        self._loading = False
        self._update_counter()

    def _collect(self):
        if self._loading:
            return
        out = []
        for i in range(self.list.count()):
            it = self.list.item(i)
            out.append({"text": it.text(), "done": it.checkState() == Qt.CheckState.Checked,
                        "color": it.data(Qt.ItemDataRole.UserRole)})
        self.store.data["lists"][self.cur] = out
        self.store.save()
        self._update_counter()

    def _update_counter(self):
        items = self.store.data["lists"].get(self.cur, [])
        self.counter.setText(tr("task_counter", d=sum(1 for t in items if t["done"]), n=len(items)))

    def open_count(self):
        return sum(1 for lst in self.store.data["lists"].values() for t in lst if not t["done"])

    # ---- actions
    def add_task(self):
        text = self.input.text().strip()
        if not text:
            return
        self.list.addItem(self._make_item({"text": text, "done": False, "color": None}))
        self.input.clear()
        self._collect()

    def _item_changed(self, it):
        if self._loading:
            return
        self._style(it)
        self._collect()

    def _edit_item(self, it):
        text, ok = QInputDialog.getText(self, tr("task_edit"), tr("task_edit"), text=it.text())
        if ok and text.strip():
            it.setText(text.strip())

    def _menu(self, pos):
        it = self.list.itemAt(pos)
        if not it:
            return
        m = QMenu(self)
        m.addAction(tr("task_edit"), lambda: self._edit_item(it))
        sub = m.addMenu(tr("task_color"))
        for key, hexcol in COLORS.items():
            sub.addAction(tr("color_" + key), lambda h=hexcol: self._set_color(it, h))
        m.addAction(tr("task_remove"), lambda: (self.list.takeItem(self.list.row(it)), self._collect()))
        m.exec(self.list.mapToGlobal(pos))

    def _set_color(self, it, hexcol):
        it.setData(Qt.ItemDataRole.UserRole, hexcol)
        self._style(it)
        self._collect()

    def _hide_toggled(self, v):
        self.store.data["hide_done"] = v
        for i in range(self.list.count()):
            self._style(self.list.item(i))
        self.store.save()

    def clear_done(self):
        for i in reversed(range(self.list.count())):
            if self.list.item(i).checkState() == Qt.CheckState.Checked:
                self.list.takeItem(i)
        self._collect()

    def new_list(self):
        name, ok = QInputDialog.getText(self, tr("task_new_list"), tr("task_list_name"))
        name = name.strip()
        if ok and name and name not in self.store.data["lists"]:
            self.store.data["lists"][name] = []
            self.store.data["current"] = name
            self.store.save()
            self._fill_combo()

    def rename_list(self):
        name, ok = QInputDialog.getText(self, tr("task_rename"), tr("task_list_name"), text=self.cur)
        name = name.strip()
        if ok and name and name != self.cur and name not in self.store.data["lists"]:
            lists = self.store.data["lists"]
            self.store.data["lists"] = {(name if k == self.cur else k): v for k, v in lists.items()}
            self.store.data["current"] = name
            self.store.save()
            self._fill_combo()

    def delete_list(self):
        lists = self.store.data["lists"]
        if len(lists) <= 1:
            lists[self.cur] = []
        else:
            del lists[self.cur]
            self.store.data["current"] = next(iter(lists))
        self.store.save()
        self._fill_combo()

    def shutdown(self):
        self.store.save()
