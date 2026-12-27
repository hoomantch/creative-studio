@echo off
rem Pilih mode model pengendali Creative Studio.
rem Pemakaian: mode.cmd local-ai | free | manual
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "MODE_FILE=%PROJECT_ROOT%\core\mode.json"
set "MODE=%~1"

if "%MODE%"=="" (
  if exist "%MODE_FILE%" (
    echo Mode aktif saat ini:
    type "%MODE_FILE%"
  ) else (
    echo Mode belum ditetapkan. Pakai: mode.cmd local-ai ^| free ^| manual
  )
  exit /b 0
)

if /i not "%MODE%"=="local-ai" if /i not "%MODE%"=="free" if /i not "%MODE%"=="manual" (
  echo Mode tidak dikenal: %MODE%
  echo Pakai: mode.cmd local-ai ^| free ^| manual
  exit /b 1
)

> "%MODE_FILE%" echo {
>> "%MODE_FILE%" echo   "mode": "%MODE%",
>> "%MODE_FILE%" echo   "updated": "%DATE% %TIME%"
>> "%MODE_FILE%" echo }

echo Mode disimpan: %MODE%
if /i "%MODE%"=="local-ai" echo   - Qwen4 lokal via proxy Strata 47900. Default privat.
if /i "%MODE%"=="free" echo   - Model gratis OpenCode. Persetujuan eksplisit sebelum data keluar.
if /i "%MODE%"=="manual" echo   - Pilih model lewat /models di sesi aktif.
endlocal