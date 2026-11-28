#!/usr/bin/env bash
# Runs NBI Watcher from source. First run creates .venv and installs everything.
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
python -m pip install -q -r requirements.txt
python main.py
