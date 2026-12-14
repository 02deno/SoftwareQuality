@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" -B -X utf8 src\backup.py
pause
