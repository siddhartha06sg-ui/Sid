@echo off
title Omni-Agent Launcher
color 0B
cd /d "%~dp0"

echo ==============================================
echo            OMNI-AGENT LAUNCHER
echo ==============================================
echo.

REM --- Step 1: find Python ---
set PY=
where python >nul 2>nul && set PY=python
if "%PY%"=="" ( where python3 >nul 2>nul && set PY=python3 )
if "%PY%"=="" ( where py >nul 2>nul && set PY=py )

if "%PY%"=="" (
  echo [PROBLEM] Python was not found on this computer.
  echo.
  echo Please install Python from:  https://www.python.org/downloads/
  echo IMPORTANT: on the first install screen, TICK the box
  echo            "Add python.exe to PATH"  before clicking Install.
  echo.
  echo After installing, close this window and double-click START.bat again.
  echo.
  pause
  exit /b
)

echo [OK] Found Python: %PY%
echo.

REM --- Step 2: make sure .env exists ---
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo [OK] Created your settings file: .env
  echo.
  echo NEXT: open the file named ".env" in this folder with Notepad
  echo and paste your free Groq key after  OMNI_CHAT_API_KEY=
  echo Get a free key at:  https://console.groq.com
  echo.
  echo You can still try IMAGES right now without any key.
  echo.
  pause
)

REM --- Step 3: choose mode ---
echo What do you want to start?
echo   [1] Terminal chat   (type in this window)
echo   [2] Web chat        (opens in your browser)
echo.
set /p MODE="Type 1 or 2 then press Enter: "

if "%MODE%"=="2" (
  echo.
  echo Starting web UI...  When it says "running", open this in your browser:
  echo     http://localhost:8000
  echo.
  start "" "http://localhost:8000"
  %PY% web.py
) else (
  echo.
  %PY% cli.py
)

echo.
echo (Omni-Agent has stopped.)
pause
