@echo off
rem Self-test ringan Creative Studio.
rem Pemakaian: scripts\selftest.cmd [--require-runtime] [--heavy]
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "PY=%PROJECT_ROOT%\ai\python\cpython-3.12.16-windows-x86_64-none\python.exe"
if not exist "%PY%" (
  echo [selftest.cmd] ERROR: project Python not found at "%PY%" 1>&2
  exit /b 1
)
set "PYTHONDONTWRITEBYTECODE=1"
"%PY%" "%PROJECT_ROOT%\core\selftest.py" %*
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
