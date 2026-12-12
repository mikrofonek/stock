#!/bin/bash
set -e
cd "$(dirname "$0")"
trap 'rc=$?; if [ "$rc" -ne 0 ]; then echo "Spuštění selhalo (kód $rc). Zkontrolujte výpis výše."; read -r -p "Stiskněte Enter..." || true; fi' EXIT
python3 -c 'import sys; assert sys.version_info >= (3,11), "Vyžadován Python 3.11 nebo novější"'
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
PY=.venv/bin/python
if ! "$PY" check_startup.py --dependencies; then
  echo "Instaluji potřebné knihovny (poprvé je nutný internet)..."
  "$PY" -m pip install -r requirements.txt
fi
"$PY" check_startup.py
if [ "${1:-}" = --check ]; then exit 0; fi
"$PY" app.py
