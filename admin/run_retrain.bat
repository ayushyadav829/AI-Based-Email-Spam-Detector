@echo off
cd /d "%~dp0.."
python admin\health_check.py
python admin\retrain.py
pause
