@echo off
cd /d "%~dp0"
python "%~dp0tools\headshot_manager.py"
if errorlevel 1 (
    echo.
    pause
)
