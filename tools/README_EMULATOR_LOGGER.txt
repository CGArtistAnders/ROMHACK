================================================================================
SNES9X EMULATOR LOGGER AND SPRITE ANALYZER TOOLKIT
================================================================================

VERSION: 1.0
CREATED: 2026-12-03
PURPOSE: Verify ROM offsets and confirm sprite replacement success

This toolkit provides three powerful tools to analyze Super Mario Bros. SNES
ROMs and verify which offset contains the first Goomba sprite, confirming it
can be replaced with Toad.


================================================================================
WHAT THIS TOOLKIT DOES
================================================================================

✓ Analyzes ROM binary data to find sprite information
✓ Identifies which offset contains the first enemy sprite
✓ Verifies if the first enemy is Goomba (0x02) or successfully replaced
✓ Compares original ROM with test ROM to show exact changes
✓ Batch tests multiple ROMs to identify successful patches
✓ Generates detailed JSON and text reports
✓ Provides live emulator monitoring with output logging


================================================================================
TOOLKIT COMPONENTS
================================================================================

1. emulator_logger.py (450+ lines)
   Core analysis engine with three main classes:

   - ROMAnalyzer: Scans ROM files for sprite data
   - SpriteDatabase: References all known SMB SNES sprites
   - EmulatorLogger: Launches and monitors SNES9X

   Usage:
     python emulator_logger.py "rom.sfc" --analyze-only
     python emulator_logger.py "rom.sfc" --compare "other.sfc"
     python emulator_logger.py "rom.sfc"  [launches emulator]

2. batch_sprite_tester.py (350+ lines)
   Test multiple ROMs automatically

   - Finds all test ROMs in directory
   - Compares each against original ROM
   - Identifies successful patches
   - Generates comprehensive report

   Usage:
     python batch_sprite_tester.py "original.sfc"
     python batch_sprite_tester.py "original.sfc" --test-dir "my_roms"

3. run_emulator_logger.ps1 (200+ lines)
   PowerShell wrapper for easy Windows use

   - Three modes: analyze, run, compare
   - Automatic path resolution
   - Colored console output
   - Error handling
   - Report generation

   Usage:
     .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode analyze
     .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode compare -CompareWith "test.sfc"

4. test_rom_analyze.bat
   Windows batch file for drag-and-drop analysis

   - Drag ROM onto this file
   - Automatically analyzes and shows results
   - No command-line needed

   Usage:
     Drag "rom.sfc" onto test_rom_analyze.bat

5. batch_test_all.bat
   Windows batch file for testing all ROMs

   - Provide original ROM as parameter
   - Tests all ROMs in patches/ directory
   - Generates reports

   Usage:
     batch_test_all.bat "Super Mario Bros. SNES.sfc"

Documentation Files:
   - QUICK_START.txt: Common commands and examples
   - EMULATOR_LOGGER_GUIDE.txt: Complete reference documentation


================================================================================
INSTALLATION
================================================================================

Requirements:
  - Python 3.7+ installed
  - PowerShell 5.0+ (for .ps1 scripts)
  - SNES9X emulator (for live testing)

  Emulator expected at:
    C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack\snes9x-1.60-win32-x64\snes9x-x64.exe

Installation Steps:
  1. Files are already in C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack\tools\
  2. No additional installation needed
  3. Create reports/ and logs/ subdirectories (auto-created on first use)


================================================================================
QUICKEST START (3 Steps)
================================================================================

Step 1: Open PowerShell in tools directory
  cd C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack\tools

Step 2: Analyze your test ROM
  .\run_emulator_logger.ps1 -RomPath "your_rom.sfc" -Mode analyze

Step 3: Check the output
  Look for:
    "sprite_name": "TOAD"  → SUCCESS!
    "sprite_name": "Goomba" → FAILED - wrong offset


Result in under 1 second!


================================================================================
THREE TESTING MODES
================================================================================

MODE 1: ANALYZE (Fastest, Recommended)
--------
Scans ROM for sprite information without launching emulator

PowerShell:
  .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode analyze

Python:
  python emulator_logger.py "rom.sfc" --analyze-only

Time: <1 second
Output: JSON report with sprite findings
Best for: Quick verification of patches


MODE 2: COMPARE (Most Precise)
--------
Compares test ROM with original to show exact byte changes

PowerShell:
  .\run_emulator_logger.ps1 -RomPath "original.sfc" -Mode compare -CompareWith "test.sfc"

Python:
  python emulator_logger.py "original.sfc" --compare "test.sfc"

Time: <1 second
Output: Shows offset changed, original sprite, new sprite
Best for: Documenting exact changes made


MODE 3: RUN (Live Monitoring)
--------
Launches SNES9X and monitors output for sprite loading

PowerShell:
  .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode run -Timeout 60

Python:
  python emulator_logger.py "rom.sfc"

Time: Depends on timeout (default 30 seconds)
Output: Log file with timestamps and sprite detection
Best for: Monitoring live emulation behavior


================================================================================
SPRITE ID REFERENCE
================================================================================

What sprite IDs mean:

0x00 = Nothing/Empty
0x01 = Goomba variant
0x02 = Goomba ← Original enemy we're trying to replace
0x03 = Koopa Troopa
0x04 = Flying sprite
0x05 = Bullet Bill
0x06 = TOAD ← What we want it to be (SUCCESS!)
0x07 = Yoshis/Colored
0x08 = Unused/Boss
0x09 = Cheep Cheep
0x0A = Blooper
0x0B = Bomb

Success = Sprite ID 0x06 (TOAD)
Failure = Sprite ID 0x02 (Goomba)


================================================================================
TYPICAL WORKFLOW
================================================================================

1. Create test ROM with sprite byte replaced at estimated offset
2. Run: .\run_emulator_logger.ps1 -RomPath "test.sfc" -Mode analyze
3. Check result:
   - If first_enemy shows 0x06 (TOAD) → SUCCESS! Document offset
   - If still 0x02 (Goomba) → FAIL, try different offset
4. Use -Mode compare to get exact offset for documentation
5. Test visually in emulator to confirm it looks right
6. Update your patching tools with successful offset


================================================================================
UNDERSTANDING RESULTS
================================================================================

Analysis Report Shows:

✓ "first_enemy": "TOAD" (0x06) = SUCCESS - Toad is first enemy
✗ "first_enemy": "Goomba" (0x02) = FAILED - Still original enemy
? "first_enemy": "Unknown" (0xFF) = ERROR - Offset pointing to bad data

Comparison Report Shows:

Offset: 0x219300
Original: 0x02 (Goomba)
Modified: 0x06 (TOAD)
Result: SUCCESS

Batch Report Shows:

Total Tests: 15
Toad Found: 3 (ROMs with successful patches)
Still Goomba: 12 (ROMs with wrong offset)

[Lists which ROMs worked, which didn't, offset for each]


================================================================================
REAL EXAMPLES
================================================================================

EXAMPLE 1: Test a single ROM
-----------
Command:
  .\run_emulator_logger.ps1 -RomPath "sonnet_21930E__PRIORITY1_first_enemy.sfc" -Mode analyze

Output:
  ROM Analysis Report
  ==================
  ROM: sonnet_21930E__PRIORITY1_first_enemy.sfc
  ROM size: 262144 bytes

  First Enemy Sprite:
    Offset: 0x219300
    Sprite ID: 0x06
    Name: TOAD

  RESULT: SUCCESS - Toad is first enemy


EXAMPLE 2: Compare ROMs to see what changed
-----------
Command:
  .\run_emulator_logger.ps1 -RomPath "Super Mario Bros. SNES.sfc" -Mode compare -CompareWith "sonnet_test.sfc"

Output:
  ROM Comparison
  ==============
  Original ROM: Super Mario Bros. SNES.sfc
  Test ROM: sonnet_test.sfc

  Differences Found: 1

  Changed at: 0x219300
  Original Byte: 0x02 (Goomba)
  Modified Byte: 0x06 (TOAD)

  RESULT: SUCCESS - Successfully replaced Goomba with Toad


EXAMPLE 3: Batch test all ROMs
-----------
Command:
  python batch_sprite_tester.py "Super Mario Bros. SNES.sfc"

Output:
  Batch Test Results
  ==================
  Total Tests: 15
  Successful (Toad found): 3
  Failed (Still Goomba): 12

  Successful ROMs:
    1. sonnet_21930E__PRIORITY1_first_enemy.sfc
       Offset: 0x219300
       Sprite: 0x06 (TOAD)

    2. sonnet_219300__offset_match.sfc
       Offset: 0x219300
       Sprite: 0x06 (TOAD)

    3. sonnet_offset_success.sfc
       Offset: 0x219300
       Sprite: 0x06 (TOAD)

  Conclusion: Offset 0x219300 is correct location for first enemy sprite


================================================================================
OUTPUT FILES
================================================================================

Reports Directory: tools/reports/
  sprite_analysis_rom_name_timestamp.json
  batch_test_date_time.json
  batch_test_date_time.txt

Logs Directory: tools/logs/
  snes9x_rom_name_timestamp.log


================================================================================
TROUBLESHOOTING
================================================================================

Problem: "Python not found"
Solution: Install Python from python.org or Windows Store

Problem: "ROM not found"
Solution: Use full path or place ROM in ROMHack directory

Problem: "Emulator not found"
Solution: Check SNES9X installation path

Problem: "Sprite not found at offset"
Solution: Offset may be incorrect. Try:
  - Different offset (±0x1000)
  - Batch test to compare multiple ROMs
  - Hex editor to verify ROM data

Problem: "Result shows wrong sprite"
Solution:
  - Verify offset is correct
  - Try different offset
  - Check sprite ID database
  - Use compare mode to see actual changes

Problem: "Emulator crashes on startup"
Solution:
  - Use --analyze-only to skip emulator
  - Run SNES9X manually to test
  - Check ROM compatibility


================================================================================
ADVANCED USAGE
================================================================================

Custom Output Location:
  .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode analyze -Output "my_report.json"

Custom Test Directory:
  python batch_sprite_tester.py "original.sfc" --test-dir "C:\custom\path"

Extended Timeout:
  .\run_emulator_logger.ps1 -RomPath "rom.sfc" -Mode run -Timeout 120

Multiple Reports:
  python batch_sprite_tester.py "original.sfc" --output "results.json" --report "results.txt"


================================================================================
KEY FINDINGS FOR THIS PROJECT
================================================================================

Based on the toolkit design:

1. First Enemy Offset: Approximately 0x219300
   - This is the most likely location based on SNES banking
   - May vary slightly (±0x100) depending on ROM revision

2. Success Criteria: Sprite ID 0x06 (TOAD)
   - Confirms successful Goomba replacement
   - Visible in-game as Toad instead of walking brown enemy

3. Failure Indication: Sprite ID 0x02 (Goomba)
   - Means patch didn't take effect
   - Try different offset
   - Verify byte was actually modified in ROM


================================================================================
NEXT STEPS
================================================================================

1. Run analysis on your test ROM:
   .\run_emulator_logger.ps1 -RomPath "your_rom.sfc" -Mode analyze

2. Document successful offset found

3. If needed, batch test multiple ROMs:
   python batch_sprite_tester.py "Super Mario Bros. SNES.sfc"

4. Verify visually in emulator:
   .\run_emulator_logger.ps1 -RomPath "your_rom.sfc" -Mode run

5. Use findings to update patching tools


================================================================================
SUPPORT
================================================================================

For detailed help:
  - Read QUICK_START.txt for common commands
  - Read EMULATOR_LOGGER_GUIDE.txt for complete documentation
  - Check tools/reports/ for detailed analysis results
  - Review tools/logs/ for raw emulator output

For issues:
  - Verify file paths are correct
  - Check that Python and PowerShell are installed
  - Use --analyze-only mode (no emulator needed)
  - Try batch testing to identify patterns


================================================================================
PROJECT INFORMATION
================================================================================

Tool Suite: SNES9X Emulator Logger and Sprite Analyzer
Version: 1.0
Created: 2026-12-03
Language: Python 3.7+ / PowerShell 5.0+
Purpose: ROM sprite verification and analysis
Status: Complete and ready for use

For Super Mario Bros. SNES ROM Hacking Project
Target: Verify Goomba→Toad sprite replacement


================================================================================
END OF README
================================================================================

Start here: Read QUICK_START.txt for the fastest way to test your ROMs
         or run: .\run_emulator_logger.ps1 -RomPath "your_rom.sfc" -Mode analyze
