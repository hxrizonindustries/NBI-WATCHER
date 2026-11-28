"""NBI Watcher entry point."""
import os
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from nbi import APP_NAME
from nbi.paths import resource
from nbi.store import Settings
from nbi.theme import QSS
from nbi.window import Shell


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NebulaIndustries.NBIWatcher")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    app.setWindowIcon(QIcon(str(resource("assets", "nbi.png"))))
    app.setQuitOnLastWindowClosed(True)
    win = Shell(Settings())
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
