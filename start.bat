@echo off
setlocal
cd /d "%~dp0"
if not exist .runtime call install.bat
if not exist .runtime exit /b 1
set "ENV=.venv-cpu"
findstr /x /c:"gpu" .runtime >nul && set "ENV=.venv-gpu"
if not exist "%ENV%\Scripts\pythonw.exe" (
    echo Run install.bat again.
    pause
    exit /b 1
)
start "" "%ENV%\Scripts\pythonw.exe" src\gui.py
