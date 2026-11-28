"""Item parsing + prices (EVE ESI for names/status, Fuzzwork for market aggregates). No API key needed."""
import json
import re
import urllib.request

from ..constants import ESI, FUZZWORK, USER_AGENT
from ..store import JsonStore

HUBS = {
    "jita": ("Jita 4-4", 60003760),
    "amarr": ("Amarr VIII", 60008494),
    "dodixie": ("Dodixie IX", 60011866),
    "rens": ("Rens VI", 60004588),
    "hek": ("Hek VIII", 60005686),
}
BASES = ["sell", "buy", "split", "sell_pct", "buy_pct"]

_cache = JsonStore("name_cache", {})


def _http(url, body=None, timeout=20):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def server_status():
    """{'players': N, 'server_version': ..., 'start_time': ...} or raises when Tranquility is down."""
    return _http(f"{ESI}/status/?datasource=tranquility", timeout=10)


# ---------------------------------------------------------------- parsing
def _num(s):
    d = re.sub(r"[^\d]", "", s)
    return int(d) if d else None


def parse_items(text):
    """Understands EVE copy/paste formats: 'Name<TAB>Qty...', '1,000 Name', '1000 x Name', 'Name x1000', 'Name'."""
    totals = {}
    order = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        name, qty = None, 1
        if "\t" in line:                                    # inventory / cargo list copy
            cols = [c.strip() for c in line.split("\t")]
            name = cols[0]
            if len(cols) > 1 and re.fullmatch(r"[\d.,\s]+", cols[1] or "x"):
                qty = _num(cols[1]) or 1
        else:
            m = re.match(r"^([\d.,\s]+?)\s*[xX*]?\s+(.+)$", line)            # "1,000 x Tritanium"
            m2 = re.match(r"^(.+?)\s*[xX*]\s*([\d.,]+)$", line)               # "Tritanium x1000"
            m3 = re.match(r"^(.+?)\s{2,}([\d.,]+)$", line)                    # "Tritanium   1,000"
            if m and re.search(r"\d", m.group(1)) and not re.match(r"^\d", m.group(2)):
                qty, name = _num(m.group(1)) or 1, m.group(2).strip()
            elif m2:
                name, qty = m2.group(1).strip(), _num(m2.group(2)) or 1
            elif m3:
                name, qty = m3.group(1).strip(), _num(m3.group(2)) or 1
            else:
                name = line
        if not name:
            continue
        key = name.lower()
        if key not in totals:
            totals[key] = [name, 0]
            order.append(key)
        totals[key][1] += qty
    return [(totals[k][0], totals[k][1]) for k in order]


# ---------------------------------------------------------------- lookups
def resolve_ids(names):
    """name -> (type_id, canonical_name). Uses a local cache, asks ESI only for unknown names."""
    out, todo = {}, []
    for n in names:
        hit = _cache.data.get(n.lower())
        if hit:
            out[n.lower()] = tuple(hit)
        else:
            todo.append(n)
    for i in range(0, len(todo), 400):
        chunk = todo[i:i + 400]
        res = _http(f"{ESI}/universe/ids/?datasource=tranquility&language=en", body=chunk)
        for t in res.get("inventory_types", []) or []:
            out[t["name"].lower()] = (t["id"], t["name"])
            _cache.data[t["name"].lower()] = [t["id"], t["name"]]
    # case-insensitive match for the names the user typed
    for n in names:
        if n.lower() not in out:
            for k, v in list(out.items()):
                if k == n.lower():
                    out[n.lower()] = v
    _cache.save()
    return out


def fetch_prices(type_ids, station):
    """id -> dict(buy_max, sell_min, buy_pct, sell_pct) from Fuzzwork aggregates."""
    prices = {}
    ids = list(type_ids)
    for i in range(0, len(ids), 150):
        chunk = ids[i:i + 150]
        data = _http(f"{FUZZWORK}?station={station}&types={','.join(map(str, chunk))}")
        for tid, v in data.items():
            b, s = v.get("buy", {}), v.get("sell", {})
            f = lambda d, k: float(d.get(k, 0) or 0)  # noqa: E731
            prices[int(tid)] = {"buy_max": f(b, "max"), "sell_min": f(s, "min"),
                                "buy_pct": f(b, "percentile"), "sell_pct": f(s, "percentile")}
    return prices


def appraise(text, hub):
    """Full pipeline (runs in a worker thread). Returns {'rows': [...], 'missing': [...]}."""
    items = parse_items(text)
    if not items:
        return {"rows": [], "missing": []}
    ids = resolve_ids([n for n, _ in items])
    rows, missing = [], []
    for name, qty in items:
        hit = ids.get(name.lower())
        if hit:
            rows.append({"id": hit[0], "name": hit[1], "qty": qty})
        else:
            missing.append(name)
    prices = fetch_prices({r["id"] for r in rows}, HUBS[hub][1]) if rows else {}
    for r in rows:
        r.update(prices.get(r["id"], {"buy_max": 0.0, "sell_min": 0.0, "buy_pct": 0.0, "sell_pct": 0.0}))
    return {"rows": rows, "missing": missing}


def unit_price(row, basis, percent):
    if basis == "buy":
        v = row["buy_max"]
    elif basis == "split":
        v = (row["buy_max"] + row["sell_min"]) / 2
    elif basis == "sell_pct":
        v = row["sell_pct"]
    elif basis == "buy_pct":
        v = row["buy_pct"]
    else:
        v = row["sell_min"]
    return v * percent / 100.0
