# NBI Watcher — Nebula Industries toolkit for EVE Online

Lobby (local + EVE time, date, server status) · D-Scan & cargo watcher with phone alerts ·
Janice-style price calculator · Notes · Task lists · Timers & alarms · Autoclicker · Settings (ES / EN / FR).
Rounded NBI window you can move, resize and **lock**. Updates itself from GitHub.

## 1. Work on it (VS Code)
1. Put this folder at `C:\Horizon Coding\NBI Watcher`.
2. Open the folder in VS Code (**File → Open Folder**).
3. Double-click `run_dev.bat` once (creates `.venv`, installs everything, starts the app).
   After that just press **F5** in VS Code.
4. Optional, for OCR while developing: install Tesseract (https://github.com/UB-Mannheim/tesseract/wiki).

## 2. Where things are
| Want to change…                 | File |
|---------------------------------|------|
| Colors / look                   | `nbi/theme.py` |
| Texts / translations            | `nbi/strings.py` |
| The window, title bar, lock     | `nbi/window.py` |
| A tab                           | `nbi/tabs/<tab>.py` |
| Engines (OCR, prices, ntfy…)    | `nbi/core/` |
| GitHub repo + notification icon | `nbi/constants.py`  **(edit once)** |
| Version number                  | `nbi/_version.py` (release script does it) |

## 3. Publish for members (one time setup)
1. Create a **public** GitHub repository, e.g. `NBI-Watcher`.
2. Edit `GITHUB_REPO` in `nbi/constants.py` and `REPO` in `install.sh` (`your-user/NBI-Watcher`).
3. Upload the folder (git init → add → commit → push to `main`). The notification icon is served from
   `assets/nbi_icon.png` in that repo, so it must be on `main`.
4. Run `release.bat` and type a version (e.g. `2.0.0`). GitHub Actions builds
   `NBI-Watcher-Setup.exe` (Windows wizard) and `NBI-Watcher-linux-x86_64.tar.gz`, and publishes them under **Releases**.

## 4. Install (members)
* **Windows:** download `NBI-Watcher-Setup.exe` from Releases → double-click → pick language and folder → Install.
  Running a newer Setup over an old install updates it in place (settings are kept).
* **Linux:** `curl -fsSL https://raw.githubusercontent.com/<user>/NBI-Watcher/main/install.sh | bash`
* Windows SmartScreen may warn about an unsigned app: **More info → Run anyway**.

## 5. Updating
Change code → `release.bat` with a higher version. Every installed copy checks GitHub at start
(and via Settings → *Check for updates*), asks, downloads and reinstalls itself.

## 6. Notes
* Settings, notes, tasks, timers live in `%APPDATA%\NBI Watcher` (Linux: `~/.config/NBI Watcher`).
* Linux: screen reading and the global autoclicker hotkey need an **X11** session (not Wayland).
* Prices use EVE ESI (item names) + Fuzzwork (market aggregates): free, no API key.
* The autoclicker is a generic tool. EVE Online's rules forbid input automation in the game; using it there can get an account banned.
