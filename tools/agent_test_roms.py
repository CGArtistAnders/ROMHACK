#!/usr/bin/env python3
"""
Agent Test Runner - Test all ROMs and produce parseable output for Claude/Haiku
Automated verification of which ROM offset contains first enemy sprite
"""

import subprocess
import json
import sys
from pathlib import Path
from datetime import datetime

class AgentTestRunner:
    """Run tests programmatically and report results"""

    def __init__(self, base_path: str = None):
        if base_path:
            self.base_path = Path(base_path)
        else:
            self.base_path = Path(r"C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack")

        self.tools_path = self.base_path / "tools"
        self.patches_path = self.base_path / "patches"
        self.original_rom = self.base_path / "Super Mario Bros. SNES.sfc"

    def find_test_roms(self) -> list:
        """Find all test ROMs"""
        test_roms = []

        # Look for priority ROMs first
        priority_roms = sorted(list(self.patches_path.glob('*PRIORITY*first_enemy*.sfc')))
        test_roms.extend(priority_roms)

        # Then other test ROMs
        other_roms = sorted(list(self.patches_path.glob('sonnet_*.sfc')))
        for rom in other_roms:
            if rom not in test_roms:
                test_roms.append(rom)

        return test_roms

    def test_rom(self, rom_path: Path) -> dict:
        """Test a single ROM using the analyzer in agent mode"""

        result = {
            'rom_name': rom_path.name,
            'rom_path': str(rom_path),
            'status': 'ERROR',
            'offset': None,
            'sprite_id': None,
            'sprite_name': None,
            'result': 'UNKNOWN'
        }

        try:
            # Run analyzer in agent mode
            cmd = [
                sys.executable,
                str(self.tools_path / "emulator_logger.py"),
                str(rom_path),
                "--analyze-only",
                "--agent-mode"
            ]

            # Execute and capture output
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if proc.returncode != 0:
                result['status'] = 'EXECUTION_ERROR'
                result['error'] = proc.stderr[:200] if proc.stderr else "Unknown error"
                return result

            # Parse output
            lines = proc.stdout.strip().split('\n')
            output_dict = {}

            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    output_dict[key.strip()] = value.strip()

            # Extract relevant fields
            result['status'] = 'SUCCESS'
            result['offset'] = output_dict.get('OFFSET')
            result['sprite_id'] = output_dict.get('FIRST_ENEMY_SPRITE_ID')
            result['sprite_name'] = output_dict.get('FIRST_ENEMY_NAME')
            result['result'] = output_dict.get('RESULT', 'UNKNOWN')

            # Determine if successful
            if result['sprite_name'] and 'toad' in result['sprite_name'].lower():
                result['is_success'] = True
            elif 'goomba' in result['sprite_name'].lower() if result['sprite_name'] else False:
                result['is_success'] = False
            else:
                result['is_success'] = None

            return result

        except subprocess.TimeoutExpired:
            result['status'] = 'TIMEOUT'
            return result
        except Exception as e:
            result['status'] = 'EXCEPTION'
            result['error'] = str(e)
            return result

    def run_all_tests(self) -> dict:
        """Run all tests and generate report"""

        test_roms = self.find_test_roms()

        if not test_roms:
            return {
                'status': 'ERROR',
                'message': 'No test ROMs found',
                'test_directory': str(self.patches_path)
            }

        results = {
            'timestamp': datetime.now().isoformat(),
            'base_path': str(self.base_path),
            'original_rom': str(self.original_rom),
            'test_directory': str(self.patches_path),
            'total_roms_tested': len(test_roms),
            'successful_roms': [],
            'failed_roms': [],
            'error_roms': [],
            'unknown_roms': [],
            'all_results': []
        }

        print(f"Testing {len(test_roms)} ROMs...")
        print("="*80)

        for idx, rom_path in enumerate(test_roms, 1):
            rom_name = rom_path.name
            print(f"[{idx}/{len(test_roms)}] Testing: {rom_name}...", end=' ', flush=True)

            test_result = self.test_rom(rom_path)
            results['all_results'].append(test_result)

            # Categorize result
            if test_result['status'] == 'SUCCESS':
                if test_result.get('is_success') == True:
                    results['successful_roms'].append(test_result)
                    print("SUCCESS (Toad found)")
                elif test_result.get('is_success') == False:
                    results['failed_roms'].append(test_result)
                    print("FAILED (Still Goomba)")
                else:
                    results['unknown_roms'].append(test_result)
                    print(f"UNKNOWN ({test_result.get('sprite_name', 'Unknown sprite')})")
            else:
                results['error_roms'].append(test_result)
                print(f"ERROR ({test_result['status']})")

        return results

    def print_report(self, results: dict):
        """Print report in agent-friendly format"""

        print("\n" + "="*80)
        print("TEST RESULTS SUMMARY")
        print("="*80 + "\n")

        # Overall stats
        print(f"Total ROMs Tested: {results['total_roms_tested']}")
        print(f"Successful (Toad found): {len(results['successful_roms'])}")
        print(f"Failed (Still Goomba): {len(results['failed_roms'])}")
        print(f"Unknown: {len(results['unknown_roms'])}")
        print(f"Errors: {len(results['error_roms'])}")
        print()

        # Successful ROMs
        if results['successful_roms']:
            print("SUCCESS ROMS (Toad found):")
            print("-"*80)
            for rom_result in results['successful_roms']:
                print(f"ROM: {rom_result['rom_name']}")
                print(f"  Offset: {rom_result['offset']}")
                print(f"  Sprite ID: {rom_result['sprite_id']}")
                print(f"  Sprite Name: {rom_result['sprite_name']}")
                print()

        # Failed ROMs
        if results['failed_roms']:
            print("FAILED ROMS (Still Goomba):")
            print("-"*80)
            for rom_result in results['failed_roms'][:5]:  # Show first 5
                print(f"ROM: {rom_result['rom_name']}")
                print(f"  Offset: {rom_result['offset']}")
                print(f"  Sprite ID: {rom_result['sprite_id']}")
                print()
            if len(results['failed_roms']) > 5:
                print(f"... and {len(results['failed_roms'])-5} more\n")

        # Unknown ROMs
        if results['unknown_roms']:
            print("UNKNOWN ROMS:")
            print("-"*80)
            for rom_result in results['unknown_roms'][:3]:
                print(f"ROM: {rom_result['rom_name']}")
                print(f"  Sprite: {rom_result['sprite_name']}")
                print()

        # Error ROMs
        if results['error_roms']:
            print("ERROR ROMS:")
            print("-"*80)
            for rom_result in results['error_roms'][:3]:
                print(f"ROM: {rom_result['rom_name']}")
                print(f"  Error: {rom_result['status']}")
                print()

        print("="*80)

        # Conclusion
        if results['successful_roms']:
            print("CONCLUSION: Toad replacement is possible!")
            print()
            for rom in results['successful_roms']:
                print(f"Use offset {rom['offset']} (sprite ID {rom['sprite_id']})")
        else:
            print("CONCLUSION: No successful Toad replacements found yet")
            print("           Try different offsets or sprite IDs")

        print("="*80)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Agent test runner for ROM sprite verification')
    parser.add_argument('--base-path', default=r'C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack',
                       help='Base path for ROM directory')
    parser.add_argument('--output', help='Output file for JSON results')

    args = parser.parse_args()

    runner = AgentTestRunner(args.base_path)
    results = runner.run_all_tests()

    # Print report
    runner.print_report(results)

    # Save JSON
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {args.output}")

    # Exit with appropriate code
    if results['successful_roms']:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()
