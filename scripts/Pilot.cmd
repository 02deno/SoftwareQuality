@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" -B -X utf8 src\study.py --open
if errorlevel 1 pause
