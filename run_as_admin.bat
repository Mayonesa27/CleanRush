@echo off
setlocal
python --version >nul 2>&1
if errorlevel 1 (
    echo Python no esta en el PATH del sistema.
    pause
    exit /b 1
)
powershell -NoProfile -Command "Start-Process -FilePath python -Verb RunAs -ArgumentList '\"%~dp0cleanrush.py\"'"
endlocal
