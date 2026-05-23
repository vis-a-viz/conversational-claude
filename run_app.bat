@echo off
REM ============================================
REM Hidden Console App Launcher
REM ============================================
REM This batch file launches the Python application
REM using pythonw.exe to run completely hidden

setlocal enabledelayedexpansion

REM Get the directory where this batch file is located
set "SCRIPT_DIR=%~dp0"

REM Change to that directory
cd /d "!SCRIPT_DIR!"

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Launch the app using pythonw.exe (no console window)
start "" pythonw.exe hidden_console_app.py

REM Exit this batch file
exit /b 0
