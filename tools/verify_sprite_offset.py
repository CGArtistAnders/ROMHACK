#!/usr/bin/env python3
"""
Sprite Offset Verifier - Simple verification script for Claude/Haiku use
Tests all ROMs and reports which ones have successful sprite replacements
"""

import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime

def analyze_rom(rom_path: str) -> dict:
    """Analyze a single ROM and return results"""
    try:
        result = subprocess.run(
            [sys.executable, 'emulator_logger.py', rom_path, '--analyze-only', '--agent-mode'],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=str(Path(__file__).parent)
        )

        output = {}
        for line in result.stdout.strip().split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                output[key.strip()] = value.strip()

        return output
    except Exception as e:
        return {'ERROR': str(e)}


def test_all_roms() -> dict:
    """Test all ROMs and report findings"""
    base_path = Path(r'C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack')
    patches_path = base_path / 'patches'

    # Find all test ROMs
    roms = sorted(list(patches_path.glob('sonnet_*.sfc')))

    results = {
        'timestamp': datetime.now().isoformat(),
        'total_tested': len(roms),
        'roms_with_toad': [],
        'roms_with_goomba': [],
        'roms_with_unknown': [],
        'detailed_results': []
    }

    for rom in roms:
        analysis = analyze_rom(str(rom))

        result = {
            'name': rom.name,
            'sprite_id': analysis.get('FIRST_ENEMY_SPRITE_ID', 'UNKNOWN'),
            'sprite_name': analysis.get('FIRST_ENEMY_NAME', 'UNKNOWN'),
            'offset': analysis.get('OFFSET', 'UNKNOWN'),
            'result': analysis.get('RESULT', 'UNKNOWN')
        }

        results['detailed_results'].append(result)

        # Categorize
        sprite_name = result['sprite_name'].lower() if result['sprite_name'] != 'UNKNOWN' else ''

        if 'toad' in sprite_name:
            results['roms_with_toad'].append(result)
        elif 'goomba' in sprite_name:
            results['roms_with_goomba'].append(result)
        else:
            results['roms_with_unknown'].append(result)

    return results


def main():
    """Main entry point"""
    print("=" * 80)
    print("SPRITE OFFSET VERIFICATION")
    print("=" * 80)
    print()

    print("Testing all ROMs in patches/ directory...")
    print()

    results = test_all_roms()

    # Print summary
    print(f"Total ROMs tested: {results['total_tested']}")
    print(f"With Toad (0x06): {len(results['roms_with_toad'])}")
    print(f"With Goomba (0x01-0x02): {len(results['roms_with_goomba'])}")
    print(f"Unknown sprite: {len(results['roms_with_unknown'])}")
    print()

    if results['roms_with_toad']:
        print("SUCCESS - ROMS WITH TOAD:")
        for rom in results['roms_with_toad']:
            print(f"  {rom['name']}")
            print(f"    Offset: {rom['offset']}")
            print(f"    Sprite: {rom['sprite_id']} ({rom['sprite_name']})")
        print()

    if results['roms_with_goomba']:
        print("FAILED - ROMS WITH GOOMBA:")
        for rom in results['roms_with_goomba'][:3]:
            print(f"  {rom['name']}")
            print(f"    Offset: {rom['offset']}")
            print(f"    Sprite: {rom['sprite_id']} ({rom['sprite_name']})")
        if len(results['roms_with_goomba']) > 3:
            print(f"  ... and {len(results['roms_with_goomba'])-3} more")
        print()

    # Print detailed results
    print("DETAILED RESULTS:")
    print("-" * 80)
    for rom in results['detailed_results']:
        print(f"{rom['name']}")
        print(f"  Sprite ID: {rom['sprite_id']}")
        print(f"  Sprite: {rom['sprite_name']}")
        print(f"  Offset: {rom['offset']}")
        print()

    # Conclusion
    print("=" * 80)
    if results['roms_with_toad']:
        print("CONCLUSION: Sprite replacement SUCCESSFUL")
        print(f"Found {len(results['roms_with_toad'])} ROM(s) with Toad as first enemy")
        return 0
    else:
        print("CONCLUSION: No successful sprite replacements found")
        print("All ROMs have Goomba or unknown sprite, not Toad")
        return 1


if __name__ == '__main__':
    sys.exit(main())
