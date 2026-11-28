"""Screen reading: cargo bar (OCR) and D-Scan list (change detection + OCR). No UI code here."""
import difflib
import os
import re
import shutil
import time
from collections import Counter

import mss
import numpy as np
from PIL import Image, ImageFilter, ImageOps

from .. import ORG_NAME  # noqa: F401
from ..paths import data_dir, install_dir, resource

try:
    import pytesseract
    _cands = [str(resource("tesseract", "tesseract.exe")),           # bundled in the Windows build
              str(install_dir() / "tesseract" / "tesseract.exe"),
              r"C:\Program Files\Tesseract-OCR\tesseract.exe",
              r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]
    for _p in _cands:
        if os.path.exists(_p):
            pytesseract.pytesseract.tesseract_cmd = _p
            _td = os.path.join(os.path.dirname(_p), "tessdata")
            if os.path.isdir(_td):
                os.environ["TESSDATA_PREFIX"] = _td
            break
except ImportError:
    pytesseract = None


def ocr_available() -> bool:
    """True when pytesseract is installed AND the tesseract program can be found."""
    if pytesseract is None:
        return False
    cmd = pytesseract.pytesseract.tesseract_cmd
    return os.path.exists(cmd) or shutil.which(cmd) is not None


def grab(region):
    left, top, w, h = region
    with mss.mss() as sct:
        shot = sct.grab({"left": left, "top": top, "width": w, "height": h})
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def parse_number(s):
    """'22,000' -> 22000 ; '1.234,5' -> 1234.5 ; '1,234.5' -> 1234.5"""
    s = s.strip(".,")
    m = re.search(r"[.,](\d{1,2})$", s)  # 1-2 digitos finales => decimales
    if m:
        s = re.sub(r"[.,]", "", s[:m.start()]) + "." + m.group(1)
    else:
        s = re.sub(r"[.,]", "", s)
    return float(s)


# ---------------------------------------------------------------- bodega (OCR)
NUM = r"\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?|\d+"


def parse_pair(txt):
    """Lectura estricta de 'usado/capacidad'. Ignora basura final (p. ej. un m3 mal leido)."""
    txt = re.sub(r"\s*/\s*", "/", txt.strip())
    txt = re.sub(r"(?<=\d)\s(?=\d{3}(?!\d))", ",", txt)  # espacio como separador de miles
    txt = txt.replace(" ", "")
    if "/" not in txt:
        return None
    left, right = txt.split("/", 1)
    lm, rm = re.findall(NUM, left), re.findall(NUM, right)
    if not lm or not rm:
        return None
    try:
        return parse_number(lm[-1]), parse_number(rm[0])
    except ValueError:
        return None


def ocr_variants(img):
    """Varias versiones del mismo recorte (tamano, umbral, polaridad)."""
    g0 = ImageOps.autocontrast(ImageOps.grayscale(img))
    g0 = g0.resize((g0.width * 4, g0.height * 4), Image.LANCZOS)
    for t in (90, 120, 150, 180):
        b = g0.point(lambda v, t=t: 0 if v > t else 255)   # texto oscuro sobre blanco
        yield ImageOps.expand(b, 30, fill=255)
    for t in (90, 120, 150):
        b = g0.point(lambda v, t=t: 255 if v > t else 0)   # texto claro sobre negro
        yield ImageOps.expand(b, 30, fill=0)


def read_inventory(img, cap_override=0, debug=False):
    """Devuelve (usado, capacidad, textos_crudos) o None. Vota entre varias lecturas."""
    if pytesseract is None:
        return None
    votes, raws = Counter(), []
    for v in ocr_variants(img):
        for psm in (7, 13):
            txt = pytesseract.image_to_string(
                v, config=f"--psm {psm} -c tessedit_char_whitelist=0123456789.,/ ").strip()
            raws.append(txt)
            pair = parse_pair(txt)
            if not pair:
                continue
            used, cap = pair
            if cap_override:
                cap = cap_override
            if cap <= 0 or used > cap * 1.001:   # lectura imposible
                continue
            votes[(used, cap)] += 1
    if debug:
        list(ocr_variants(img))[1].save(str(data_dir() / "debug_cargo.png"))
    if not votes:
        return None
    (used, cap), _ = votes.most_common(1)[0]
    return used, cap, raws


# ---------------------------------------------------------------- D-Scan
def fingerprint(img):
    """Mapa de formas del texto: gris menos su version desenfocada (filtro paso alto).
    Un destello uniforme (el verde del escaneo) se cancela; el texto permanece."""
    g = ImageOps.grayscale(img)
    blur = g.filter(ImageFilter.GaussianBlur(4))
    return np.asarray(g, dtype=np.int16) - np.asarray(blur, dtype=np.int16)


def diff_percent(a, b):
    if a.shape != b.shape:
        return 100.0
    return float((np.abs(a - b) > 30).mean() * 100)


def settle(region, first_fp, first_img, timeout=4.0):
    """Espera a que la zona deje de cambiar (destello apagado). Devuelve (huella, imagen)."""
    prev_fp, prev_img = first_fp, first_img
    end = time.time() + timeout
    while time.time() < end:
        time.sleep(0.4)
        img = grab(region)
        fp = fingerprint(img)
        if diff_percent(prev_fp, fp) < 0.3:
            return fp, img
        prev_fp, prev_img = fp, img
    return prev_fp, prev_img


def is_distance(t):
    t = t.strip()
    return t in ("-", "--") or bool(re.fullmatch(r"[\d.,\s]*\d\s*(km|m|au|ua|k)?", t, re.I))


def read_dscan(img):
    """OCR de la lista del D-Scan. Devuelve lista de dicts {name, type, raw} (sin distancia)."""
    if pytesseract is None:
        return None
    g = ImageOps.autocontrast(ImageOps.grayscale(img))
    g = g.resize((g.width * 3, g.height * 3), Image.LANCZOS)
    g = ImageOps.invert(g)  # el texto de EVE es claro sobre fondo oscuro
    data = pytesseract.image_to_data(
        g, config="--psm 6 -c preserve_interword_spaces=1", output_type=pytesseract.Output.DICT)

    lines = {}
    for i in range(len(data["text"])):
        t = data["text"][i].strip()
        try:
            conf = float(data["conf"][i])
        except (TypeError, ValueError):
            conf = -1
        if not t or conf < 25:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append((data["left"][i], data["width"][i], data["height"][i], t))

    entries = []
    for key in sorted(lines):
        words = sorted(lines[key])
        h = float(np.median([w[2] for w in words]))
        cols = [[words[0]]]
        for w in words[1:]:
            prev = cols[-1][-1]
            if w[0] - (prev[0] + prev[1]) > h * 1.0:   # hueco grande = otra columna
                cols.append([w])
            else:
                cols[-1].append(w)
        texts = [" ".join(x[3] for x in c) for c in cols]
        raw = " | ".join(texts)
        if len(texts) > 1 and is_distance(texts[-1]):
            texts = texts[:-1]
        texts = [t for t in texts if re.search(r"[A-Za-z0-9]{2,}", t)]
        if not texts:
            continue
        name, typ = texts[0], (texts[1] if len(texts) > 1 else "")
        if name.lower() in ("name", "nombre"):   # cabecera de la tabla
            continue
        entries.append({"name": name, "type": typ, "raw": raw})
    return entries


def entry_key(e):
    return re.sub(r"[^a-z0-9]", "", (e["name"] + e["type"]).lower())


def entry_text(e):
    if e["type"] and e["type"].lower() != e["name"].lower():
        return f"{e['name']} ({e['type']})"
    return e["name"]


def new_entries(prev, cur):
    """Entradas de `cur` que no estaban en `prev` (tolerante a pequenos fallos de OCR)."""
    pool = [entry_key(e) for e in prev]
    new = []
    for e in cur:
        k = entry_key(e)
        idx = None
        for i, p in enumerate(pool):
            if p == k or difflib.SequenceMatcher(None, p, k).ratio() >= 0.82:
                idx = i
                break
        if idx is None:
            new.append(e)
        else:
            pool.pop(idx)
    return new


