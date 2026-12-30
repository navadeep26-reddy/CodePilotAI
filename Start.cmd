@echo off
setlocal
cd /d "%~dp0"
if exist "%ProgramFiles%\nodejs\node.exe" set "PATH=%ProgramFiles%\nodejs;%PATH%"
if exist "%LocalAppData%\Programs\nodejs\node.exe" set "PATH=%LocalAppData%\Programs\nodejs;%PATH%"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "frontend\node_modules\.bin\vite.cmd" goto setup
where npm.cmd >nul 2>&1 || goto setup
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,httpx" || goto setup
goto launch
:setup
call "%~dp0Setup.cmd"
if errorlevel 1 goto fail
:launch
start "CodePilot API" /D "%CD%" cmd /k .venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
start "CodePilot UI" /D "%CD%\frontend" cmd /k npm.cmd run dev -- --host localhost --port 5173 --strictPort
echo Waiting for local servers...
".venv\Scripts\python.exe" "%~dp0wait_for_servers.py"
if errorlevel 1 goto fail
start "" "http://localhost:5173/"
echo Keep both server windows open. Close them to stop CodePilot AI.
exit /b 0
:fail
echo Launch failed. Check the messages above and the server windows.
pause
exit /b 1
