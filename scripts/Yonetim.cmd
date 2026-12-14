@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" -B -X utf8 src\online.py
if errorlevel 1 pause
