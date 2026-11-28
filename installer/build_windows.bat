@echo off
setlocal
cd /d "%~dp0.."
title NBI Watcher - build Windows installer
set "TESS=C:\Program Files\Tesseract-OCR"
set "VERSION="
for /f "tokens=3 delims= " %%v in ('findstr /b "VERSION" nbi\_version.py') do set "VERSION=%%~v"
echo ============================================================
echo   NBI Watcher %VERSION% : build the Windows installer
echo   (installs what is missing automatically)
echo ============================================================

python --version >nul 2>nul
if not errorlevel 1 goto have_python
where winget >nul 2>nul
if errorlevel 1 goto no_winget
echo Installing Python...
winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
echo Python installed. CLOSE this window and run build_windows.bat again.
pause
exit /b 0
:have_python

if exist "%TESS%\tesseract.exe" goto have_tess
where winget >nul 2>nul
if errorlevel 1 goto no_winget
echo Installing Tesseract OCR...
winget install -e --id UB-Mannheim.TesseractOCR --silent --accept-package-agreements --accept-source-agreements
if not exist "%TESS%\tesseract.exe" goto tess_fail
:have_tess

set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not "%ISCC%"=="" goto have_inno
where winget >nul 2>nul
if errorlevel 1 goto no_winget
echo Installing Inno Setup...
winget install -e --id JRSoftware.InnoSetup --silent --accept-package-agreements --accept-source-agreements
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" goto inno_fail
:have_inno

echo [1/3] Installing Python libraries...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto fail

echo [2/3] Building the program (a few minutes)...
if exist tess_stage rmdir /s /q tess_stage
robocopy "%TESS%" tess_stage /E /XD doc /XF unins000.exe unins000.dat >nul
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
python -m PyInstaller --noconfirm --clean --windowed --name NBI-Watcher --icon assets\nbi.ico --add-data "assets;assets" --add-data "tess_stage;tesseract" main.py
if errorlevel 1 goto fail
rmdir /s /q tess_stage

echo [3/3] Creating the installer...
"%ISCC%" /DMyAppVersion=%VERSION% installer\NBI-Watcher.iss
if errorlevel 1 goto fail

echo.
echo DONE!  Installer: dist_installer\NBI-Watcher-Setup.exe
explorer dist_installer
pause
exit /b 0

:no_winget
echo [ERROR] winget not available. Install Python 3.12, Tesseract and Inno Setup manually, then run again.
pause
exit /b 1
:tess_fail
echo [ERROR] Could not install Tesseract. Get it from https://github.com/UB-Mannheim/tesseract/wiki
pause
exit /b 1
:inno_fail
echo [ERROR] Could not install Inno Setup. Get it from https://jrsoftware.org/isdl.php
pause
exit /b 1
:fail
echo [ERROR] Build failed. Read the messages above.
pause
exit /b 1
