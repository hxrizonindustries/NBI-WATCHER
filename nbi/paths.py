import os
import sys
from pathlib import Path

from . import APP_NAME


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> Path:
    """Where bundled files (assets, tesseract) live: next to the code, or inside the packaged app."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def resource(*parts) -> Path:
    return resource_dir().joinpath(*parts)


def install_dir() -> Path:
    """Folder of the installed program (used by the updater)."""
    return Path(sys.executable).parent if frozen() else Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Settings, notes, tasks, timers... survive updates and uninstalls."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d
