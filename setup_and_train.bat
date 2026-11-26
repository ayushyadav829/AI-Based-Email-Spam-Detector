@echo off
cd /d "%~dp0"
echo === Step 1: installing packages ===
pip install -r requirements.txt
if not exist email.csv (
  echo.
  echo ERROR: email.csv not found in this folder. Put your dataset here first ^(columns: text, label^).
  pause
  exit /b 1
)
echo === Step 2: training model ^(takes a few minutes^) ===
python train_model.py
echo.
echo Done. Now run start_app.bat or start_server.bat
pause
