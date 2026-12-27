@echo off
REM HyperFrames wrapper for Creative Studio
REM - telemetry off (keys HyperFrames 0.10.69 actually reads)
REM - config home kept inside the project (no ~/.hyperframes)
REM - path gate: project-internal paths only, junctions rejected

setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "HF_DIR=%PROJECT_ROOT%\core\hyperframes"
set "HF_PY=%PROJECT_ROOT%\ai\python\cpython-3.12.16-windows-x86_64-none\python.exe"
set "HF_CLI=%HF_DIR%\node_modules\.bin\hyperframes.cmd"

if not exist "%HF_CLI%" (
    echo [hf.cmd] ERROR: HyperFrames CLI not found at "%HF_CLI%" 1>&2
    exit /b 1
)

REM Telemetry off. These are the opt-out variables HyperFrames reads.
set "HYPERFRAMES_NO_TELEMETRY=1"
set "DO_NOT_TRACK=1"

REM Keep the HyperFrames config home inside the project.
set "HYPERFRAMES_CONFIG_DIR=%PROJECT_ROOT%\core\hf-home"

REM Point HyperFrames at the project-local FFmpeg binaries.
set "FFPROBE_EXE="
for /d %%D in ("%PROJECT_ROOT%\core\ffmpeg\*") do (
    if exist "%%~fD\bin\ffprobe.exe" set "FFPROBE_EXE=%%~fD\bin\ffprobe.exe"
)
if defined FFPROBE_EXE (
    set "HYPERFRAMES_FFPROBE_PATH=!FFPROBE_EXE!"
    for %%F in ("!FFPROBE_EXE!") do set "FFMPEG_EXE=%%~dpFffmpeg.exe"
    if exist "!FFMPEG_EXE!" set "HYPERFRAMES_FFMPEG_PATH=!FFMPEG_EXE!"
)

REM Path gate: every path argument must stay inside the project,
REM no junction or reparse point components, foreign projects rejected.
"%HF_PY%" "%SCRIPT_DIR%hf_path_check.py" "%PROJECT_ROOT%" %*
if errorlevel 1 (
    echo [hf.cmd] Path rejected by hf_path_check 1>&2
    exit /b 1
)

call "%HF_CLI%" %*
set "RC=%ERRORLEVEL%"

endlocal & exit /b %RC%
