@echo off
REM Batch test all ROMs
REM Requires the original ROM as parameter

setlocal enabledelayedexpansion

set "ORIGINAL_ROM=%~1"

if "!ORIGINAL_ROM!"=="" (
    echo.
    echo Batch Test All ROMs
    echo ====================
    echo.
    echo Usage: batch_test_all.bat "original_rom.sfc"
    echo.
    echo This will test all ROMs in the patches/ directory
    echo and identify which ones have Toad
    echo.
    echo Example:
    echo   batch_test_all.bat "Super Mario Bros. SNES.sfc"
    echo.
    pause
    exit /b 1
)

if not exist "!ORIGINAL_ROM!" (
    echo Error: Original ROM not found: !ORIGINAL_ROM!
    pause
    exit /b 1
)

echo.
echo ============================================================
echo BATCH TEST ALL ROMS
echo ============================================================
echo.
echo Original ROM: !ORIGINAL_ROM!
echo.

cd /d "%~dp0"

REM Create reports directory
if not exist "reports" mkdir "reports"

REM Generate filename
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c%%a%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a%%b)

set "OUTPUT_JSON=reports\batch_test_!mydate!_!mytime!.json"
set "OUTPUT_REPORT=reports\batch_test_!mydate!_!mytime!.txt"

REM Run Python batch tester
python batch_sprite_tester.py "!ORIGINAL_ROM!" --output "!OUTPUT_JSON!" --report "!OUTPUT_REPORT!"

echo.
echo Results saved to:
echo   JSON: !OUTPUT_JSON!
echo   Text: !OUTPUT_REPORT!
echo.
echo Press any key to close...
pause
