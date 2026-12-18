@echo off
setlocal
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
cd /d "%APP_DIR%"

if exist "%APP_DIR%\.venv\Scripts\pythonw.exe" (
    set "RT_LINK=C:\Users\Public\OceanWhalePetRT"
    if exist "%RT_LINK%" rmdir "%RT_LINK%" >nul 2>&1
    mklink /J "%RT_LINK%" "%APP_DIR%\.venv" >nul 2>&1
    if exist "%RT_LINK%\Scripts\pythonw.exe" (
        start "" "%RT_LINK%\Scripts\pythonw.exe" "%APP_DIR%\pet.py"
        exit /b 0
    )
    start "" "%APP_DIR%\.venv\Scripts\pythonw.exe" "%APP_DIR%\pet.py"
    exit /b 0
)

start "" pythonw "%APP_DIR%\pet.py"
