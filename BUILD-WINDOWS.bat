@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller || exit /b 1
py -3 build_release.py --native || exit /b 1
