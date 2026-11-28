@echo off
rem Publishes a new version: asks for the number, commits, tags and pushes. GitHub builds + publishes the installers.
cd /d "%~dp0"
set /p V=New version number (example 2.0.1): 
if "%V%"=="" exit /b 1
echo VERSION = "%V%"> nbi\_version.py
git add -A
git commit -m "Release v%V%"
git tag v%V%
git push
git push --tags
echo.
echo Done. In a few minutes the installer appears under GitHub ^> Releases and members get the update automatically.
pause
