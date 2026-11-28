from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..store import JsonStore


class NotesTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.store = JsonStore("notes", {"notes": [{"title": "Note 1", "text": ""}], "current": 0})
        self._loading = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(190)
        self.b_new = QPushButton()
        self.b_del = QPushButton()
        self.b_del.setObjectName("danger")
        left.addWidget(self.list, 1)
        left.addWidget(self.b_new)
        left.addWidget(self.b_del)
        self.editor = QPlainTextEdit()
        lay.addLayout(left)
        lay.addWidget(self.editor, 1)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.store.save)
        self._fill_list()
        self.list.currentRowChanged.connect(self._select)
        self.list.itemChanged.connect(self._renamed)
        self.editor.textChanged.connect(self._edited)
        self.b_new.clicked.connect(self.new_note)
        self.b_del.clicked.connect(self.delete_note)
        self.list.setCurrentRow(min(self.store.data.get("current", 0), self.list.count() - 1))

    def retranslate(self):
        self.b_new.setText(tr("note_new"))
        self.b_del.setText(tr("note_delete"))
        self.editor.setPlaceholderText(tr("note_placeholder"))

    def _fill_list(self):
        self._loading = True
        self.list.clear()
        for n in self.store.data["notes"]:
            it = QListWidgetItem(n["title"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
            self.list.addItem(it)
        self._loading = False

    def _select(self, i):
        notes = self.store.data["notes"]
        if not 0 <= i < len(notes):
            return
        self._loading = True
        self.editor.setPlainText(notes[i]["text"])
        self._loading = False
        self.store.data["current"] = i
        self._timer.start(600)

    def _edited(self):
        i = self.list.currentRow()
        if self._loading or not 0 <= i < len(self.store.data["notes"]):
            return
        self.store.data["notes"][i]["text"] = self.editor.toPlainText()
        self._timer.start(600)

    def _renamed(self, item):
        if self._loading:
            return
        i = self.list.row(item)
        if 0 <= i < len(self.store.data["notes"]):
            self.store.data["notes"][i]["title"] = item.text() or f"Note {i + 1}"
            self._timer.start(600)

    def new_note(self):
        n = len(self.store.data["notes"]) + 1
        self.store.data["notes"].append({"title": f"Note {n}", "text": ""})
        self._fill_list()
        self.list.setCurrentRow(self.list.count() - 1)
        self.editor.setFocus()
        self.store.save()

    def delete_note(self):
        i = self.list.currentRow()
        if not 0 <= i < len(self.store.data["notes"]):
            return
        del self.store.data["notes"][i]
        if not self.store.data["notes"]:
            self.store.data["notes"].append({"title": "Note 1", "text": ""})
        self._fill_list()
        self.list.setCurrentRow(min(i, self.list.count() - 1))
        self.store.save()

    def shutdown(self):
        self.store.save()
