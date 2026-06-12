@echo off
cd /d "%~dp0"
if not exist ".venv" (
    py -3.10 -m venv .venv 2>nul || py -3 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Installation complete.
echo Run jarvis with ^"python jarvis.py^" or double-click run.bat
pause
