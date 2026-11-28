#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
read -rp "New version number (example 2.0.1): " V
echo "VERSION = \"$V\"" > nbi/_version.py
git add -A && git commit -m "Release v$V" && git tag "v$V" && git push && git push --tags
echo "Done. GitHub builds the installers; members get the update automatically."
