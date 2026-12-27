@echo off
setlocal
title MP3 Tag Studio Launcher
pushd "%~dp0"

set "PY_CMD="
where python >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD where py >nul 2>&1 && set "PY_CMD=py -3"

if not exist ".venv\Scripts\python.exe" (
    if not defined PY_CMD (
        echo [ERROR] Python 3.10+ was not found in PATH.
        echo Please install Python from https://www.python.org/downloads/ and check "Add Python to PATH".
        pause
        popd
        exit /b 1
    )
    echo Creating virtual environment...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        popd
        exit /b 1
    )
    echo Installing dependencies...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install packages from requirements.txt.
        pause
        popd
        exit /b 1
    )
)

echo Starting MP3 Tag Studio...
start "" ".venv\Scripts\pythonw.exe" "mp3_tagger.py"
popd
endlocal
