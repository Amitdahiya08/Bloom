@echo off
rem Start Bloom on Windows: double-click this file.
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if errorlevel 1 (
  echo.
  echo [bloom] Bloom stopped with a problem. Read the lines above.
  echo [bloom] Press any key to close this window.
  pause >nul
)
endlocal
