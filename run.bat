@echo off
REM One-click setup + run for Windows
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate
python -m pip install -q -r requirements.txt
python manage.py migrate
python manage.py seed_demo
echo.
echo Open http://127.0.0.1:8000  (Ctrl+C to stop)
python manage.py runserver
