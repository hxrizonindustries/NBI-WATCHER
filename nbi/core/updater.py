"""Auto-update from GitHub Releases.

Windows: downloads NBI-Watcher-Setup.exe and runs it silently (the installer replaces the old version in place).
Linux:   downloads the .tar.gz and overlays it on the installed folder, then restarts.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from .. import VERSION
from ..constants import GITHUB_REPO, USER_AGENT
from ..paths import frozen, install_dir


def parse_version(v):
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(remote, local=VERSION):
    return parse_version(remote) > parse_version(local)


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_latest():
    """Returns {'version','url','asset_name','asset_url'} (asset_* may be None) or None."""
    if "YOUR-GITHUB-USER" in GITHUB_REPO:
        return None
    with _get(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest") as r:
        rel = json.loads(r.read().decode("utf-8"))
    asset = None
    for a in rel.get("assets", []):
        n = a["name"].lower()
        if os.name == "nt" and n.endswith(".exe") and "setup" in n:
            asset = a
        elif os.name != "nt" and n.endswith(".tar.gz"):
            asset = a
    return {"version": rel.get("tag_name", "0"), "url": rel.get("html_url", ""),
            "asset_name": asset["name"] if asset else None,
            "asset_url": asset["browser_download_url"] if asset else None}


class UpdateWorker(QThread):
    progress = Signal(int)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, url, name):
        super().__init__()
        self.url, self.name = url, name

    def run(self):
        try:
            dest = Path(tempfile.mkdtemp(prefix="nbi-update-")) / self.name
            with _get(self.url, timeout=30) as r, open(dest, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        self.progress.emit(int(got * 100 / total))
            self.done.emit(str(dest))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


def _overlay(src: Path, dst: Path):
    """Copy src over dst. Files are unlinked first so a running binary can be replaced on Linux."""
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            target.mkdir(exist_ok=True)
            _overlay(item, target)
        else:
            if target.exists() or target.is_symlink():
                target.unlink()
            shutil.copy2(item, target)


def apply_update(path: str) -> bool:
    """Starts the update. Returns True when the app must quit now (Windows). On Linux it restarts itself."""
    p = Path(path)
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200                      # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        subprocess.Popen([str(p), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
                         creationflags=flags, close_fds=True)
        return True
    tmp = Path(tempfile.mkdtemp(prefix="nbi-extract-"))
    with tarfile.open(p) as t:
        t.extractall(tmp)
    roots = [d for d in tmp.iterdir() if d.is_dir()]
    src = roots[0] if len(roots) == 1 else tmp
    _overlay(src, install_dir())
    exe = str(install_dir() / "NBI-Watcher")
    os.execv(exe, [exe])
    return False


def can_self_update():
    return frozen()
