@echo off
setlocal
cd /d "%~dp0"
call "%~dp0Setup.cmd" || exit /b 1
start "CodePilot API" /D "%~dp0" cmd /k .venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
start "CodePilot UI" /D "%~dp0frontend" cmd /k npm.cmd run dev -- --host localhost --port 5173 --strictPort
echo Waiting for local servers...
".venv\Scripts\python.exe" -c "import time,urllib.request; urls=['http://localhost:8000/api/health','http://localhost:5173/']; deadline=time.monotonic()+60; exec('for url in urls:\n while True:\n  try:\n   urllib.request.urlopen(url,timeout=2).close(); break\n  except OSError:\n   if time.monotonic()>deadline: raise SystemExit(1)\n   time.sleep(1)')" 
if errorlevel 1 (
    echo Servers did not become ready. Check the API and UI windows.
    pause
    exit /b 1
)
start "" "http://localhost:5173/"
echo Keep both server windows open. Close them to stop CodePilot AI.
exit /b 0
