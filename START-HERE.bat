@echo off
title Traffic Flow Analyzer launcher
set "ROOT=%~dp0"

where python >nul 2>nul
if %errorlevel%==0 (set "PY=python") else (
  where py >nul 2>nul
  if %errorlevel%==0 (set "PY=py") else (
    echo Python was not found. Install it from python.org and tick "Add Python to PATH".
    pause
    exit /b 1
  )
)
where npm >nul 2>nul
if not %errorlevel%==0 (
  echo Node.js was not found. Install the LTS version from nodejs.org, then run this file again.
  pause
  exit /b 1
)

echo Starting the backend window...
start "BACKEND - keep open" cmd /k "cd /d "%ROOT%backend" && (if not exist .venv %PY% -m venv .venv) && call .venv\Scripts\activate && pip install -r requirements.txt && python run.py"

echo Starting the frontend window...
start "FRONTEND - keep open" cmd /k "cd /d "%ROOT%frontend" && npm install && npm run dev"

echo.
echo Two new black windows opened. Wait until the FRONTEND one shows "Local: http://localhost:5173/"
echo (the first time can take 3-5 minutes). Then your browser will open.
timeout /t 120 /nobreak >nul
start http://localhost:5173
