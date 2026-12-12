@echo off
cd /d "%~dp0"
py -3 -c "import sys; assert sys.version_info >= (3,11)" || goto fail
if not exist .venv\Scripts\python.exe py -3 -m venv .venv || goto fail
set "PY=.venv\Scripts\python.exe"
"%PY%" check_startup.py --dependencies
if errorlevel 1 (
  "%PY%" -m pip install -r requirements.txt || goto fail
)
"%PY%" check_startup.py || goto fail
if "%~1"=="--check" exit /b 0
"%PY%" app.py || goto fail
exit /b 0
:fail
echo Spusteni selhalo. Zkontrolujte vypis vyse.
pause
exit /b 1
