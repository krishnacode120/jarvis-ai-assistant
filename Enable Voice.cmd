@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" --voice
if errorlevel 1 (
    echo Voice setup failed. Typed commands are still available in JARVIS.
    pause
    exit /b 1
)
pause
