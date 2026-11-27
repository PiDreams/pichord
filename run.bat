@echo off
setlocal
cd /d "%~dp0"

set "PY=python"
where python >nul 2>nul
if errorlevel 1 set "PY=py -3"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the PiChord virtual environment...
    %PY% -m venv .venv
    if errorlevel 1 goto failed
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" run.py %*
exit /b %errorlevel%

:failed
echo PiChord setup failed. Check that Python 3.11 or newer is installed.
pause
exit /b 1
