@echo off
cd /d "%~dp0"
echo Starting Spam Checker... keep this window open.
start "" http://127.0.0.1:8000
python api_server.py
pause
