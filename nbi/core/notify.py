"""Phone notifications through ntfy."""
import base64
import time
import urllib.error
import urllib.parse
import urllib.request

from .. import ORG_NAME
from ..constants import USER_AGENT
from .asyncutil import run_async


def enc_header(s):
    """HTTP headers with accents/symbols (RFC 2047) so ntfy shows them correctly."""
    try:
        s.encode("ascii")
        return s
    except UnicodeEncodeError:
        return "=?UTF-8?B?" + base64.b64encode(s.encode("utf-8")).decode("ascii") + "?="


def normalize_target(cfg):
    """Accepts 'mytopic', '/mytopic' or a full URL pasted by mistake. Returns (server, topic)."""
    server = (cfg.get("server") or "https://ntfy.sh").strip().rstrip("/")
    topic = (cfg.get("topic") or "").strip()
    if topic.lower().startswith(("http://", "https://")):
        server, _, topic = topic.rstrip("/").rpartition("/")
    topic = topic.strip("/ ").split("/")[-1]
    if not server.lower().startswith(("http://", "https://")):
        server = "https://" + server
    return server, topic


def ntfy_send(cfg, title, message, priority="high", tags="rocket"):
    """Returns the HTTP status code; raises with a readable error."""
    server, topic = normalize_target(cfg)
    if not topic:
        raise ValueError("empty topic")
    headers = {"Title": enc_header(f"{ORG_NAME} · {title}"), "Priority": priority,
               "Tags": tags, "User-Agent": USER_AGENT}
    if cfg.get("icon_url"):
        headers["Icon"] = cfg["icon_url"]
    if cfg.get("token"):
        headers["Authorization"] = f"Bearer {cfg['token']}"
    url = f"{server}/{urllib.parse.quote(topic, safe='')}"
    last = None
    for _ in range(2):                        # one retry for network hiccups
        try:
            req = urllib.request.Request(url, data=message.encode("utf-8"),
                                         headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:   # server answered with an error: do not retry
            body = e.read()[:200].decode("utf-8", "replace")
            raise RuntimeError(f"HTTP {e.code} {body}".strip())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2)
    raise last


class Notifier:
    def __init__(self, settings):
        self.settings = settings

    def cfg(self):
        s = self.settings.data
        return {"server": s["server"], "topic": s["topic"], "token": s["token"],
                "icon_url": s["icon_url"]}

    def target(self):
        server, topic = normalize_target(self.cfg())
        return f"{server}/{topic}"

    def send(self, title, message, tags="rocket", priority="high"):
        return ntfy_send(self.cfg(), title, message, priority, tags)

    def send_async(self, title, message, tags="rocket", priority="high", callback=None):
        run_async(lambda: self.send(title, message, tags, priority), callback or (lambda r, e: None))
