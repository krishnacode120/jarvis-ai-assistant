@echo off
setlocal
cd /d "%~dp0"
echo Close JARVIS before continuing. This reinstalls packages and voice models.
echo Your saved notes, tasks, and preferences are kept.
pause
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" --repair
if errorlevel 1 (
    echo.
    echo Repair could not finish. Read the message above for the next step.
    pause
    exit /b 1
)
