@echo off
setlocal

:: Automatically locate bootstrapper.py in the same folder as this .cmd file
set "SCRIPT=%~dp0run.py"

if not exist "%SCRIPT%" (
    echo [ERROR] Could not find "%SCRIPT%"
    pause
    exit /b 1
)

:: 1. Detect real Python (using --version bypasses the fake Windows Store python.exe stub)
set "PY_CMD="
python --version >nul 2>&1
if %errorlevel% equ 0 (
    set "PY_CMD=python"
) else (
    py --version >nul 2>&1
    if %errorlevel% equ 0 (
        set "PY_CMD=py"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python is not installed or not found in PATH.
    pause
    exit /b 1
)

:: 2. Launch in the best available terminal (Windows Terminal -> PowerShell -> Legacy CMD)
where wt.exe >nul 2>&1
if %errorlevel% equ 0 (
    wt.exe powershell.exe -Command "& %PY_CMD% '%SCRIPT%'"
    exit /b 0
)

where powershell.exe >nul 2>&1
if %errorlevel% equ 0 (
    start "Bootstrapper" powershell.exe -Command "& %PY_CMD% '%SCRIPT%'"
    exit /b 0
)

start "Bootstrapper" cmd.exe /c "%PY_CMD% "%SCRIPT%""
exit /b 0


