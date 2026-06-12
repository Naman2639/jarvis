@echo off
cd /d "%~dp0"
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install pyinstaller
pyinstaller --onefile jarvis.py
if exist dist\jarvis.exe (
    echo.
    echo Build complete: dist\jarvis.exe
) else (
    echo.
    echo Build failed.
)
pause
