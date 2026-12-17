@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo ROADWATCH - FIRST-TIME SETUP
echo ============================================

if exist ".venv\Scripts\python.exe" goto install_deps

set "PY_CMD="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.12 --version >nul 2>nul && set "PY_CMD=py -3.12"
  if not defined PY_CMD py -3.11 --version >nul 2>nul && set "PY_CMD=py -3.11"
  if not defined PY_CMD py -3.10 --version >nul 2>nul && set "PY_CMD=py -3.10"
)
if not defined PY_CMD (
  where python >nul 2>nul
  if not errorlevel 1 (
    python -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] < (3,13) else 1)" >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
  )
)
if not defined PY_CMD (
  echo ERROR: Python 3.10, 3.11, or 3.12 was not found.
  echo Install Python 3.12 from https://www.python.org/downloads/ and enable Add Python to PATH.
  goto failed
)

echo Creating the RoadWatch virtual environment...
%PY_CMD% -m venv .venv
if errorlevel 1 goto failed

:install_deps
echo Checking and installing RoadWatch dependencies. This may take several minutes on first setup...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
>".venv\.roadwatch_deps_installed" echo installed

echo.
echo SETUP COMPLETE. You can now double-click START_ROADWATCH.bat whenever you want to use RoadWatch.
if /I not "%~1"=="nopause" pause
exit /b 0

:failed
echo.
echo SETUP FAILED. Check your internet connection and Python installation.
echo If the problem continues, copy the messages above and share them with the project developer.
if /I not "%~1"=="nopause" pause
exit /b 1
