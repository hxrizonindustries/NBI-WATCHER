"""ES / EN / FR text. Strings live in nbi/strings.py. Use tr("key", name=value)."""
from .strings import STR

LANGS = {"es": "Español", "en": "English", "fr": "Français"}
LANG = "es"


def set_language(code):
    global LANG
    if code in STR:
        LANG = code


def get_language():
    return LANG


def tr(key, **kw):
    s = STR.get(LANG, {}).get(key) or STR["en"].get(key) or key
    try:
        return s.format(**kw) if kw else s
    except (KeyError, IndexError):
        return s
