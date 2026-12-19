@echo off
title Li-Ion Battery Tracking System
cd /d "%~dp0"

echo ============================================================
echo   Lithium-Ion Battery Collection ^& Recycling Tracking System
echo   Team: Anjali Bandare, Sneha Chakure, Krishna Machundre, Suyog Pawar
echo ============================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ is not installed or not in PATH.
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Starting backend server on http://127.0.0.1:8000 ...
start "" /B python backend\app.py --open

echo [2/3] Waiting for server to initialize...
timeout /t 2 /nobreak >nul

:: Verify server is up
python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')" >nul 2>&1
if errorlevel 1 (
    echo [3/3] Server taking longer than expected, opening browser anyway...
) else (
    echo [3/3] Server is running! Opening browser...
)

start "" http://127.0.0.1:8000

echo.
echo [RUNNING] Access the app at: http://127.0.0.1:8000
echo [RUNNING] Demo logins (password: demo123):
echo   Admin    - admin@liiontrack.in
echo   Staff    - staff@liiontrack.in
echo   Citizen  - citizen@liiontrack.in
echo   Recycler - recycler@liiontrack.in
echo.
echo Press Ctrl+C or close this window to stop the server.
echo ============================================================

:: Keep window open and show server output
python backend\app.py
pause
