@echo off
setlocal
cd /d "%~dp0"
if exist "%ProgramFiles%\nodejs\node.exe" set "PATH=%ProgramFiles%\nodejs;%PATH%"
if exist "%LocalAppData%\Programs\nodejs\node.exe" set "PATH=%LocalAppData%\Programs\nodejs;%PATH%"
where python >nul 2>&1 || (echo Install Python 3.11 or newer from python.org and add it to PATH. & goto fail)
python -c "import sys; sys.exit(sys.version_info < (3,11))" || (echo Python 3.11 or newer is required. & goto fail)
where node >nul 2>&1 || (echo Install Node.js 22 or newer from nodejs.org. & goto fail)
node -e "process.exit(Number(process.versions.node.split('.')[0]) < 22 ? 1 : 0)" || (echo Node.js 22 or newer is required. & goto fail)
where npm.cmd >nul 2>&1 || (echo npm.cmd not found. Reinstall Node.js. & goto fail)
if not exist "backend\requirements.txt" goto missing
if not exist "frontend\package.json" goto missing
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt || goto fail
pushd frontend
call npm.cmd install
if errorlevel 1 (popd & goto fail)
popd
echo Setup complete. Run Start.cmd to launch CodePilot AI.
exit /b 0
:missing
echo Project files missing. Extract the complete latest repository.
:fail
echo Setup failed. See the error above.
pause
exit /b 1
