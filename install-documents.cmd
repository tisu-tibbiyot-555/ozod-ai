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
".venv\Scripts\python.exe" -m pip install -r requirements-documents.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" cli.py doctor
pause
exit /b 0
:fail
echo Installation failed. Check Python 3.11+, internet connection and pip output.
pause
exit /b 1
