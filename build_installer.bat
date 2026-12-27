@echo off
setlocal
title MP3 Tag Studio 1.0.0 - Installer Builder
pushd "%~dp0"

if not exist "MP3TagStudio_1.0.0_portable.exe" (
    echo [ERROR] MP3TagStudio_1.0.0_portable.exe not found in this folder.
    echo Run build_exe.bat first.
    pause
    popd
    exit /b 1
)

set "ISCC="
if exist "%ProgramFiles%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%LocalAppData%\Programs\Inno Setup 7\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    echo [ERROR] Inno Setup 7/6 compiler ISCC.exe not found.
    echo Open installer.iss in Inno Setup and press Ctrl+F9.
    pause
    popd
    exit /b 1
)

echo Building MP3TagStudio_1.0.0_x64_installer.exe...
"%ISCC%" "installer.iss"
if errorlevel 1 (
    echo [ERROR] Installer build failed.
    pause
    popd
    exit /b 1
)

echo.
echo [DONE] Installer created: MP3TagStudio_1.0.0_x64_installer.exe
pause
popd
endlocal
