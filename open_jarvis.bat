@echo off
cd /d "%~dp0"
start "" "chrome" "http://192.168.1.7:8000" || start "" "" "http://192.168.1.7:8000"
