"""Alarm sound without extra dependencies: a small WAV is generated once and played."""
import math
import os
import shutil
import struct
import subprocess
import wave

from ..paths import data_dir


def _wav_path():
    p = data_dir() / "alarm.wav"
    if not p.exists():
        rate = 22050
        frames = bytearray()
        for _ in range(3):                                  # 3 beeps
            for i in range(int(rate * 0.18)):
                env = min(1.0, i / 400, (int(rate * 0.18) - i) / 400)
                frames += struct.pack("<h", int(9000 * env * math.sin(2 * math.pi * 880 * i / rate)))
            frames += b"\x00\x00" * int(rate * 0.12)
        with wave.open(str(p), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(bytes(frames))
    return str(p)


def play_alarm():
    try:
        path = _wav_path()
        if os.name == "nt":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return
        for cmd in (["paplay", path], ["aplay", "-q", path], ["play", "-q", path]):
            if shutil.which(cmd[0]):
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QApplication
        QApplication.beep()
    except Exception:
        pass
