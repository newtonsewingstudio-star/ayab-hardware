@echo off
setlocal
cd /d "C:\AYAB-V30-WIFI-RECOVERY" || exit /b 1
start "Stitch Studio" "C:\AYAB-V30\.venv\Scripts\pythonw.exe" -X utf8 "C:\AYAB-V30-WIFI-RECOVERY\studio.py"

