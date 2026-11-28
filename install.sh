#!/usr/bin/env bash
# NBI Watcher - Linux installer.   Usage:  curl -fsSL https://raw.githubusercontent.com/<user>/NBI-Watcher/main/install.sh | bash
set -euo pipefail
REPO="${NBI_REPO:-YOUR-GITHUB-USER/NBI-Watcher}"      # <- edit once (same value as nbi/constants.py)
APP="NBI-Watcher"
DEST="$HOME/.local/share/$APP"
have() { command -v "$1" >/dev/null 2>&1; }

echo "== NBI Watcher installer (Linux) =="
have curl || { echo "curl is required."; exit 1; }
have python3 || { echo "python3 is required (only used to read the GitHub API)."; exit 1; }

echo "-> Installing system packages (Tesseract OCR + Qt libraries). You may be asked for your password."
if have apt-get; then
  sudo apt-get update -y && sudo apt-get install -y tesseract-ocr libxcb-cursor0 libegl1 libxkbcommon-x11-0 libdbus-1-3
elif have dnf; then
  sudo dnf install -y tesseract xcb-util-cursor libxkbcommon-x11
elif have pacman; then
  sudo pacman -S --needed --noconfirm tesseract tesseract-data-eng xcb-util-cursor
elif have zypper; then
  sudo zypper install -y tesseract-ocr libxcb-cursor0
else
  echo "!! Unknown package manager: install 'tesseract' and 'libxcb-cursor' yourself."
fi

echo "-> Finding the latest version..."
URL=$(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest" | python3 -c \
 "import sys,json; r=json.load(sys.stdin); print(next(a['browser_download_url'] for a in r['assets'] if a['name'].endswith('.tar.gz')))")
TMP=$(mktemp -d)
echo "-> Downloading $URL"
curl -fL "$URL" -o "$TMP/app.tar.gz"

rm -rf "$DEST"; mkdir -p "$DEST"
tar -xzf "$TMP/app.tar.gz" -C "$DEST" --strip-components=1
rm -rf "$TMP"

mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.local/share/icons"
ln -sf "$DEST/$APP" "$HOME/.local/bin/nbi-watcher"
ICON="$HOME/.local/share/icons/nbi-watcher.png"
cp "$DEST/_internal/assets/nbi_icon.png" "$ICON" 2>/dev/null || true
cat > "$HOME/.local/share/applications/nbi-watcher.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=NBI Watcher
Comment=Nebula Industries toolkit for EVE Online
Exec=$DEST/$APP
Icon=$ICON
Terminal=false
Categories=Utility;Game;
DESK

echo
echo "Done! Open 'NBI Watcher' from your application menu, or run:  nbi-watcher"
echo "Updates install themselves from inside the app. To uninstall:  rm -rf '$DEST' ~/.local/bin/nbi-watcher ~/.local/share/applications/nbi-watcher.desktop"
echo "Note: screen reading / global hotkeys need an X11 session (not Wayland)."
