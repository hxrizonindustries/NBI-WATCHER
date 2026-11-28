#!/usr/bin/env bash
# Builds NBI-Watcher-linux-x86_64.tar.gz (run on Linux).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv-build
. .venv-build/bin/activate
pip install -q -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --name NBI-Watcher \
  --add-data "assets:assets" \
  --hidden-import pynput.keyboard._xorg --hidden-import pynput.mouse._xorg main.py
tar -C dist -czf NBI-Watcher-linux-x86_64.tar.gz NBI-Watcher
echo "DONE: NBI-Watcher-linux-x86_64.tar.gz"
