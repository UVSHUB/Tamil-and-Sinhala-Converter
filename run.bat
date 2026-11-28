@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m call_engine.run_all %*
if errorlevel 1 pause
