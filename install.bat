@echo off
setlocal
cd /d "%~dp0"
call :setup %1
if errorlevel 1 (
    echo Installation failed. See README.zh-CN.md for prerequisites.
    pause
    exit /b 1
)
echo Ready. Run start.bat to open FacePrivacy.
exit /b 0

:setup
where ffmpeg >nul 2>&1 || (echo Install FFmpeg and add it to PATH first. & exit /b 1)
set "MODE=%~1"
if not defined MODE set "MODE=auto"
if /i "%MODE%"=="auto" (
    set "MODE=cpu"
    nvidia-smi -L >nul 2>&1 && where cudnn64_9.dll >nul 2>&1 && where cublas64_12.dll >nul 2>&1 && where cudart64_12.dll >nul 2>&1 && set "MODE=gpu"
)
if /i "%MODE%"=="gpu" (
    set "REQ=requirements-gpu.txt"
) else if /i "%MODE%"=="cpu" (
    set "REQ=requirements.txt"
) else (
    echo Usage: install.bat [auto^|cpu^|gpu]
    exit /b 1
)
echo Installing %MODE% runtime
set "ENV=.venv-%MODE%"
where uv >nul 2>&1
if not errorlevel 1 (
    if not exist "%ENV%\Scripts\python.exe" py -3.12 -m venv --without-pip "%ENV%" 2>nul
    if not exist "%ENV%\Scripts\python.exe" uv venv --python 3.12 --managed-python "%ENV%"
    if not exist "%ENV%\Scripts\python.exe" exit /b 1
    uv pip install --python "%ENV%\Scripts\python.exe" -r "%REQ%" || exit /b 1
) else (
    if not exist "%ENV%\Scripts\python.exe" py -3.12 -m venv "%ENV%"
    if not exist "%ENV%\Scripts\python.exe" exit /b 1
    "%ENV%\Scripts\python.exe" -m pip install -r "%REQ%" || exit /b 1
)
"%ENV%\Scripts\python.exe" src\model_manager.py || exit /b 1
"%ENV%\Scripts\python.exe" -c "import sys;sys.path.insert(0,'src');import gui,processor,body_tracks;print('Face engine:',processor.models()[2]);body_tracks.detector()" || exit /b 1
> .runtime echo %MODE%
exit /b 0
