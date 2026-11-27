@echo off
setlocal
cd /d "%~dp0\.."

if not exist ".venv\Scripts\python.exe" (
    echo Run run.bat once to create the environment.
    exit /b 1
)

".venv\Scripts\python.exe" -m pytest
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" -m ruff check app tests run.py
if errorlevel 1 exit /b 1

echo Tests and lint passed.
