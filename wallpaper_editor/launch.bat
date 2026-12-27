@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  set "PY=python"
)
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 goto :error
)
".venv\Scripts\python.exe" -c "import PIL" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto :error
)
".venv\Scripts\python.exe" editor.py
if errorlevel 1 goto :error
exit /b 0
:error
echo.
echo Startup failed. Check Python 3.10+, network/package cache, and the error above.
pause
exit /b 1
