@echo off
rem Start Creative Studio Web UI
setlocal
set "STUDIO=C:\AI\Creative-Studio"
set "PY=%STUDIO%\ai\venv\Scripts\python.exe"

echo Starting Creative Studio UI...
echo UI will be available at: http://127.0.0.1:8765
echo.

"%PY%" "%STUDIO%\core\studio_ui.py"

endlocal
