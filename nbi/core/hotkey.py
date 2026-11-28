"""Global start/stop hotkey for the autoclicker.

Windows uses RegisterHotKey (one single key, no keyboard hook => antivirus friendly).
Linux uses pynput (X11 only)."""
import os
import sys

from PySide6.QtCore import QObject, QThread, Signal

HOTKEYS = [f"F{i}" for i in range(1, 13)] + [f"Ctrl+F{i}" for i in range(1, 13)]


def _parse(name):
    ctrl = name.lower().startswith("ctrl+")
    key = name.split("+")[-1]
    return ctrl, int(key[1:])          # (needs ctrl?, F-number)


class _WinHotkey(QThread):
    triggered = Signal()

    def __init__(self, name):
        super().__init__()
        self.ctrl, self.num = _parse(name)
        self._on = True

    def run(self):
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        MOD_CONTROL, MOD_NOREPEAT, WM_HOTKEY, PM_REMOVE = 0x0002, 0x4000, 0x0312, 1
        vk = 0x70 + self.num - 1
        if not user32.RegisterHotKey(None, 1, (MOD_CONTROL if self.ctrl else 0) | MOD_NOREPEAT, vk):
            return
        msg = wintypes.MSG()
        while self._on:
            if user32.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, PM_REMOVE):
                self.triggered.emit()
            else:
                self.msleep(30)
        user32.UnregisterHotKey(None, 1)

    def stop(self):
        self._on = False
        self.wait(1000)


class _PynputHotkey(QObject):
    triggered = Signal()

    def __init__(self, name):
        super().__init__()
        ctrl, num = _parse(name)
        self.combo = ("<ctrl>+" if ctrl else "") + f"<f{num}>"
        self._l = None

    def start(self):
        from pynput import keyboard
        self._l = keyboard.GlobalHotKeys({self.combo: self.triggered.emit})
        self._l.start()

    def stop(self):
        if self._l:
            self._l.stop()
            self._l = None


def create_hotkey(name):
    """Returns an object with .triggered (Signal), .start(), .stop() - or None when unsupported."""
    try:
        if os.name == "nt":
            return _WinHotkey(name)
        import pynput  # noqa: F401
        return _PynputHotkey(name)
    except Exception:
        return None
