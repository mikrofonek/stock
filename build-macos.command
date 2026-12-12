#!/bin/bash
set -e
cd "$(dirname "$0")"
.venv/bin/python -m pip install -r requirements.txt pyinstaller
.venv/bin/python build_release.py --native
