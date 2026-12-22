@echo off
cd /d C:\AYAB-V30-WIFI-RECOVERY
curl.exe -fsS --max-time 2 http://127.0.0.1:8765/pair >nul 2>nul
if errorlevel 1 (
  powershell.exe -NoProfile -Command "Start-Process -WindowStyle Hidden -FilePath 'C:\AYAB-V30\.venv\Scripts\python.exe' -ArgumentList 'web_bridge.py' -WorkingDirectory 'C:\AYAB-V30-WIFI-RECOVERY'; Start-Sleep -Seconds 2"
)
start "" http://127.0.0.1:8765/pair

