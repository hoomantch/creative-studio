@echo off
rem Start ComfyUI lokal untuk Creative Studio (Tahap 5).
setlocal
set "STUDIO=C:\AI\Creative-Studio"
set "PY=%STUDIO%\ai\venv\Scripts\python.exe"
set "VENV_PYTHON=%PY%"
cd /d "%STUDIO%\ai\ComfyUI"
"%PY%" main.py --listen 127.0.0.1 --port 8188 --windows-standalone-build --disable-auto-launch --fast-disk --high-ram --fast %*
endlocal