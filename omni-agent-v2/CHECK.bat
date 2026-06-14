@echo off
title Omni-Agent Diagnostic
color 0E
cd /d "%~dp0"
set PY=
where python >nul 2>nul && set PY=python
if "%PY%"=="" ( where python3 >nul 2>nul && set PY=python3 )
if "%PY%"=="" ( where py >nul 2>nul && set PY=py )
if "%PY%"=="" ( echo Python not found. & pause & exit /b )
%PY% diagnose.py
echo.
pause
