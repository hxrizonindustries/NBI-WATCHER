"""Mouse clicking at the current cursor position. Several buttons can be pressed together."""
import os
import time

BUTTONS = ["left", "right", "middle", "back", "forward"]

# Windows mouse_event flags: (down, up, data)
_WIN = {"left": (0x0002, 0x0004, 0), "right": (0x0008, 0x0010, 0), "middle": (0x0020, 0x0040, 0),
        "back": (0x0080, 0x0100, 1), "forward": (0x0080, 0x0100, 2)}


def click(buttons, double=False):
    if not buttons:
        return
    if os.name == "nt":
        import ctypes
        mouse_event = ctypes.windll.user32.mouse_event
        for i in range(2 if double else 1):
            for b in buttons:
                mouse_event(_WIN[b][0], 0, 0, _WIN[b][2], 0)
            time.sleep(0.02)
            for b in buttons:
                mouse_event(_WIN[b][1], 0, 0, _WIN[b][2], 0)
            if double and i == 0:
                time.sleep(0.05)
        return
    from pynput.mouse import Button, Controller
    ctl = Controller()
    names = {"left": "left", "right": "right", "middle": "middle", "back": "button8", "forward": "button9"}
    btns = [getattr(Button, names[b], None) for b in buttons]
    btns = [b for b in btns if b is not None]
    for i in range(2 if double else 1):
        for b in btns:
            ctl.press(b)
        time.sleep(0.02)
        for b in btns:
            ctl.release(b)
        if double and i == 0:
            time.sleep(0.05)
