@echo off
chcp 65001 >nul
cd /d "%~dp0tools"
python headshot_manager.py
if errorlevel 1 pause
