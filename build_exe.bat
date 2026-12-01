@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY (
  python --version >nul 2>&1 && set PY=python
)
if not defined PY (
  echo.
  echo [ERROR] Python was not found.
  echo Install Python 3.10+ from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer, then run this file again.
  echo.
  pause
  exit /b 1
)

echo Using: %PY%
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt || goto :fail
set "ICON="
if exist icon.ico set ICON=--icon icon.ico --add-data "icon.ico;."
%PY% -m PyInstaller --noconfirm --onefile --windowed --name NymNodeUpdater %ICON% --collect-data customtkinter nym_updater.py || goto :fail

echo.
echo DONE: dist\NymNodeUpdater.exe
pause
exit /b 0

:fail
echo.
echo [ERROR] Build failed. See the messages above.
pause
exit /b 1
