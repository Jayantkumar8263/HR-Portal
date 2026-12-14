#!/usr/bin/env bash
# One-click setup + run for Linux/macOS
set -e
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
python -m pip install -q -r requirements.txt
python manage.py migrate
python manage.py seed_demo
echo; echo "Open http://127.0.0.1:8000  (Ctrl+C to stop)"
python manage.py runserver
