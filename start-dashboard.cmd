@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  python -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3,11) else 1)"
  if errorlevel 1 goto fail
  python -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3,11) else 1)"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" web_dashboard.py
exit /b %errorlevel%
:fail
echo Python 3.11+ is required. Check your installation and virtual environment.
pause
exit /b 1
