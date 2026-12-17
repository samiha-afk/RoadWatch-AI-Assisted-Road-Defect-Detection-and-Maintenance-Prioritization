@echo off
setlocal
cd /d "%~dp0"
title RoadWatch

if not exist ".venv\Scripts\python.exe" (
  echo First-time setup is required.
  call install_windows.bat nopause
  if errorlevel 1 goto failed
)

if not exist ".venv\.roadwatch_deps_installed" (
  echo Checking project dependencies...
  call install_windows.bat nopause
  if errorlevel 1 goto failed
)

echo.
echo Starting RoadWatch...
echo Keep this window open while using the application.
echo To stop RoadWatch, close this window or press CTRL+C.
echo.
start "" /B ".venv\Scripts\python.exe" -c "import time,webbrowser; time.sleep(3); webbrowser.open('http://127.0.0.1:7860')"
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo RoadWatch could not start. Please share the error messages above.
pause
exit /b 1
