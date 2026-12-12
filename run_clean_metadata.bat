@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "TARGET=%~1"

if "%TARGET%"=="" (
    set /p "TARGET=Enter the path to your music folder: "
)

set "TARGET=%TARGET:"=%"

echo.
echo Folder: %TARGET%
echo.

uv run --with mutagen python "%~dp0clean_audio_metadata.py" "%TARGET%" --recursive

echo.
pause