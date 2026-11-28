"""Run a function in a background thread and get the result back in the UI thread."""
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

_refs = set()


class _Sig(QObject):
    done = Signal(object, object)

    def __init__(self, cb):
        super().__init__()
        self._cb = cb
        self.done.connect(self._on_done)

    @Slot(object, object)
    def _on_done(self, result, error):
        try:
            self._cb(result, error)
        finally:
            _refs.discard(self)
            self.deleteLater()


class _Task(QRunnable):
    def __init__(self, fn, sig):
        super().__init__()
        self.fn, self.sig = fn, sig

    def run(self):
        try:
            self.sig.done.emit(self.fn(), None)
        except Exception as e:  # noqa: BLE001
            self.sig.done.emit(None, e)


def run_async(fn, callback):
    """callback(result, error) is called in the UI thread."""
    sig = _Sig(callback)
    _refs.add(sig)
    QThreadPool.globalInstance().start(_Task(fn, sig))
