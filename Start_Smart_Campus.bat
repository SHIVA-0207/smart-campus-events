@echo off
title Smart Campus - College Event Management System
cd /d "%~dp0"
echo Starting Smart Campus Server...
echo Once running, your browser will open http://127.0.0.1:5000
echo Keep this window open while using the website. Press Ctrl+C to stop.
echo.
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:5000"
".venv\Scripts\python.exe" app.py
pause
