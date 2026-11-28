@echo off
rem Runs NBI Watcher from source (for editing in VS Code). First run creates .venv and installs everything.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Creating virtual environment...
  py -3 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate
python -m pip install -q -r requirements.txt
python main.py
pause
