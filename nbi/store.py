import copy
import json

from .constants import ICON_URL
from .paths import data_dir

DEFAULTS = {
    "lang": "es",
    "server": "https://ntfy.sh",
    "topic": "",
    "token": "",
    "icon_url": ICON_URL,
    "always_on_top": False,
    "locked": False,
    "opacity": 1.0,
    "geometry": None,          # [x, y, w, h]
    "maximized": False,
    "check_updates": True,
    "nav": 0,
    "notify": {"dscan": True, "cargo": True, "timers": True, "alarms": True},
    "scanner": {"dscan_region": None, "inv_region": None, "interval": 2.0,
                "full_percent": 99.0, "sensitivity": 1.0, "capacity": 0},
    "prices": {"hub": "jita", "basis": "sell", "percent": 100.0},
    "clicker": {"h": 0, "m": 0, "s": 15, "ms": 1, "rand": True, "rand_s": 5, "rand_ms": 150,
                "buttons": ["left"], "double": False, "repeat_n": 0, "hotkey": "F6"},
}


class JsonStore:
    def __init__(self, name, default):
        self.path = data_dir() / f"{name}.json"
        self.default = default
        self.data = self._load()

    def _load(self):
        try:
            return json.loads(self.path.read_text("utf-8"))
        except Exception:
            return copy.deepcopy(self.default)

    def save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), "utf-8")
            tmp.replace(self.path)
        except Exception:
            pass


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


class Settings(JsonStore):
    def __init__(self):
        super().__init__("settings", DEFAULTS)
        self.data = _merge(copy.deepcopy(DEFAULTS), self.data)
