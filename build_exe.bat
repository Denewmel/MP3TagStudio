@echo off
setlocal
title MP3 Tag Studio 1.0.0 - Portable EXE Builder
pushd "%~dp0"

set "PY_CMD="
where python >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD where py >nul 2>&1 && set "PY_CMD=py -3"

if not exist ".venv\Scripts\python.exe" (
    if not defined PY_CMD (
        echo [ERROR] Python 3.10+ was not found in PATH.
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
)

echo Installing/checking required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies or PyInstaller.
    pause
    popd
    exit /b 1
)

set "ICON_ARGS="
if exist "icon.ico" set "ICON_ARGS=--icon=icon.ico --add-data icon.ico;."

echo Building MP3TagStudio_1.0.0_portable.exe...
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --noconsole %ICON_ARGS% --collect-all customtkinter --name "MP3TagStudio_1.0.0_portable" "mp3_tagger.py"
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    popd
    exit /b 1
)

if exist "dist\MP3TagStudio_1.0.0_portable.exe" (
    copy /Y "dist\MP3TagStudio_1.0.0_portable.exe" "MP3TagStudio_1.0.0_portable.exe" >nul
    echo.
    echo [DONE] Portable file created: MP3TagStudio_1.0.0_portable.exe
)

pause
popd
endlocal
