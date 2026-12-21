@echo off
cd /d "%~dp0"
echo Starting PayFlow... the browser will open.
python main.py web
if errorlevel 1 (
  echo.
  echo Python is not installed or not in PATH. Install it from python.org and tick "Add Python to PATH".
)
pause
