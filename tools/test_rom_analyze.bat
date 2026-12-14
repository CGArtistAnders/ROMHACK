@echo off
REM Quick ROM analysis batch file
REM Drag and drop a ROM file onto this batch to analyze it

setlocal enabledelayedexpansion

if "%~1"=="" (
    echo.
    echo Usage: Drag a ROM file onto this batch file
    echo Example: test_rom_analyze.bat "my_rom.sfc"
    echo.
    pause
    exit /b 1
)

set "ROM_PATH=%~1"

if not exist "!ROM_PATH!" (
    echo Error: ROM not found: !ROM_PATH!
    pause
    exit /b 1
)

echo.
echo ============================================================
echo ROM SPRITE ANALYZER
echo ============================================================
echo.
echo ROM: !ROM_PATH!
echo.

cd /d "%~dp0"

REM Run Python analysis
python emulator_logger.py "!ROM_PATH!" --analyze-only

echo.
echo Press any key to close...
pause
