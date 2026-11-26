@echo off
rem Re-trains automatically every Sunday 3 AM (needs your PC on). Remove: schtasks /delete /tn SpamRetrain /f
schtasks /create /tn SpamRetrain /sc weekly /d SUN /st 03:00 /tr "cmd /c cd /d \"%~dp0..\" && python admin\retrain.py" /f
pause
