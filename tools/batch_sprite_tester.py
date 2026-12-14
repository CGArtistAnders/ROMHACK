#!/usr/bin/env python3
"""
Batch Sprite Tester - Analyze multiple test ROMs to find correct sprite offset
Compares all test ROMs against original and identifies which ones have Toad
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from emulator_logger import ROMAnalyzer, SpriteDatabase

class BatchSpriteTester:
    """Test multiple ROMs and generate comparison report"""

    def __init__(self, original_rom: str, test_roms_dir: str = None):
        self.original_rom = Path(original_rom)
        self.original_analyzer = ROMAnalyzer(str(self.original_rom))

        if test_roms_dir:
            self.test_roms_dir = Path(test_roms_dir)
        else:
            # Default to patches directory
            self.test_roms_dir = self.original_rom.parent.parent / "patches"

        self.results = {
            'timestamp': datetime.now().isoformat(),
            'original_rom': str(self.original_rom),
            'test_directory': str(self.test_roms_dir),
            'test_results': [],
            'summary': {
                'total_tests': 0,
                'toad_found_count': 0,
                'failed_count': 0,
                'toad_locations': [],
                'failed_locations': [],
                'sprite_id_mapping': {}
            }
        }

    def find_test_roms(self) -> list:
        """Find all test ROMs"""
        if not self.test_roms_dir.exists():
            return []

        # Look for files matching test ROM patterns
        test_roms = sorted(
            list(self.test_roms_dir.glob('test_*.sfc')) +
            list(self.test_roms_dir.glob('sonnet_*.sfc')) +
            list(self.test_roms_dir.glob('*_first_enemy*.sfc'))
        )

        return test_roms

    def test_rom(self, test_rom_path: Path) -> dict:
        """Test a single ROM"""
        test_analyzer = ROMAnalyzer(str(test_rom_path))

        # Compare with original
        comparison = self.original_analyzer.compare_roms(str(test_rom_path))

        result = {
            'rom_name': test_rom_path.name,
            'rom_path': str(test_rom_path),
            'comparison': comparison,
            'analysis': {
                'difference_count': 0,
                'changed_offset': None,
                'original_sprite': None,
                'modified_sprite': None,
                'test_result': 'UNKNOWN',
                'sprite_changed_to': None,
                'is_toad': False,
                'is_goomba': False,
            }
        }

        if comparison['status'] == 'success':
            result['analysis']['difference_count'] = comparison['difference_count']

            if comparison['difference_count'] == 1:
                # Single change - most likely a simple sprite replacement
                diff = comparison['differences'][0]
                result['analysis']['changed_offset'] = diff['offset_hex']
                result['analysis']['original_sprite'] = diff['original_hex']
                result['analysis']['modified_sprite'] = diff['modified_hex']

                modified_sprite = SpriteDatabase.get_sprite(diff['modified_byte'])
                result['analysis']['sprite_changed_to'] = modified_sprite.sprite_name

                if modified_sprite.is_toad:
                    result['analysis']['test_result'] = 'SUCCESS'
                    result['analysis']['is_toad'] = True
                elif diff['modified_byte'] == 0x02:
                    result['analysis']['test_result'] = 'FAILED'
                    result['analysis']['is_goomba'] = True
                else:
                    result['analysis']['test_result'] = 'UNKNOWN'

            elif comparison['difference_count'] > 1:
                # Multiple changes
                result['analysis']['test_result'] = 'MULTIPLE_CHANGES'
                # Find the most likely sprite change
                for diff in comparison['differences'][:5]:
                    if 0x01 <= diff['modified_byte'] <= 0x0B:
                        result['analysis']['changed_offset'] = diff['offset_hex']
                        result['analysis']['modified_sprite'] = diff['modified_hex']
                        modified_sprite = SpriteDatabase.get_sprite(diff['modified_byte'])
                        result['analysis']['sprite_changed_to'] = modified_sprite.sprite_name
                        if modified_sprite.is_toad:
                            result['analysis']['is_toad'] = True
                        break

        return result

    def run_all_tests(self) -> dict:
        """Run all test ROMs"""
        test_roms = self.find_test_roms()

        if not test_roms:
            print(f"No test ROMs found in {self.test_roms_dir}")
            return self.results

        print(f"Found {len(test_roms)} test ROM(s)")
        print("-" * 80)

        for test_rom in test_roms:
            print(f"Testing: {test_rom.name}")
            result = self.test_rom(test_rom)
            self.results['test_results'].append(result)

            # Update summary
            self.results['summary']['total_tests'] += 1

            if result['analysis']['test_result'] == 'SUCCESS':
                self.results['summary']['toad_found_count'] += 1
                self.results['summary']['toad_locations'].append({
                    'rom_name': test_rom.name,
                    'offset': result['analysis']['changed_offset'],
                    'sprite_id': result['analysis']['modified_sprite'],
                })
                print(f"  ✓ SUCCESS - Toad found!")
            elif result['analysis']['test_result'] == 'FAILED':
                self.results['summary']['failed_count'] += 1
                self.results['summary']['failed_locations'].append({
                    'rom_name': test_rom.name,
                    'offset': result['analysis']['changed_offset'],
                    'sprite_id': result['analysis']['modified_sprite'],
                })
                print(f"  ✗ FAILED - Still Goomba at {result['analysis']['changed_offset']}")
            else:
                print(f"  ? {result['analysis']['test_result']}")
                if result['analysis']['sprite_changed_to']:
                    print(f"    Sprite: {result['analysis']['sprite_changed_to']}")

            # Track sprite IDs
            if result['analysis']['modified_sprite']:
                sprite_id = result['analysis']['modified_sprite']
                if sprite_id not in self.results['summary']['sprite_id_mapping']:
                    self.results['summary']['sprite_id_mapping'][sprite_id] = []
                self.results['summary']['sprite_id_mapping'][sprite_id].append(test_rom.name)

            print()

        return self.results

    def generate_report(self) -> str:
        """Generate formatted report"""
        report = []
        report.append("="*80)
        report.append("BATCH SPRITE TEST REPORT")
        report.append("="*80)
        report.append(f"Timestamp: {self.results['timestamp']}")
        report.append(f"Original ROM: {self.original_rom.name}")
        report.append(f"Test Directory: {self.test_roms_dir}")
        report.append("")

        # Summary section
        summary = self.results['summary']
        report.append("SUMMARY")
        report.append("-"*80)
        report.append(f"Total Tests: {summary['total_tests']}")
        report.append(f"Toad Found: {summary['toad_found_count']}")
        report.append(f"Still Goomba: {summary['failed_count']}")
        report.append("")

        if summary['toad_found_count'] > 0:
            report.append("TOAD LOCATIONS (SUCCESS):")
            for location in summary['toad_locations']:
                report.append(f"  ROM: {location['rom_name']}")
                report.append(f"    Offset: {location['offset']}")
                report.append(f"    Sprite ID: {location['sprite_id']}")
            report.append("")

        if summary['failed_count'] > 0:
            report.append("FAILED TESTS (STILL GOOMBA):")
            for location in summary['failed_locations']:
                report.append(f"  ROM: {location['rom_name']}")
                report.append(f"    Offset: {location['offset']}")
                report.append(f"    Sprite ID: {location['sprite_id']}")
            report.append("")

        # Sprite ID mapping
        if summary['sprite_id_mapping']:
            report.append("SPRITE ID MAPPING:")
            for sprite_id, roms in sorted(summary['sprite_id_mapping'].items()):
                sprite = SpriteDatabase.get_sprite(int(sprite_id, 16) if isinstance(sprite_id, str) else sprite_id)
                report.append(f"  {sprite_id}: {sprite.sprite_name}")
                for rom in roms[:3]:  # Show first 3 ROMs
                    report.append(f"    - {rom}")
                if len(roms) > 3:
                    report.append(f"    ... and {len(roms)-3} more")
            report.append("")

        # Detailed results
        report.append("DETAILED RESULTS")
        report.append("-"*80)
        for result in self.results['test_results'][:20]:  # Show first 20
            report.append(f"\nROM: {result['rom_name']}")
            analysis = result['analysis']
            report.append(f"  Result: {analysis['test_result']}")
            if analysis['changed_offset']:
                report.append(f"  Changed at: {analysis['changed_offset']}")
            if analysis['original_sprite']:
                report.append(f"  Original: {analysis['original_sprite']}")
            if analysis['modified_sprite']:
                report.append(f"  Modified to: {analysis['modified_sprite']} ({analysis['sprite_changed_to']})")

        report.append("\n" + "="*80)
        return "\n".join(report)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Batch test multiple ROMs for sprite verification')
    parser.add_argument('original_rom', help='Original ROM to compare against')
    parser.add_argument('--test-dir', help='Directory containing test ROMs (default: patches/)')
    parser.add_argument('--output', help='Output file for JSON report')
    parser.add_argument('--report', help='Output file for text report')

    args = parser.parse_args()

    original_rom = Path(args.original_rom)
    if not original_rom.exists():
        print(f"ERROR: Original ROM not found: {original_rom}")
        sys.exit(1)

    # Create tester
    test_dir = args.test_dir or None
    tester = BatchSpriteTester(str(original_rom), test_dir)

    # Run all tests
    print(f"Original ROM: {original_rom.name}")
    print(f"Test Directory: {tester.test_roms_dir}")
    print()

    results = tester.run_all_tests()

    # Generate and print report
    report_text = tester.generate_report()
    print(report_text)

    # Save JSON report
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"JSON report saved to: {args.output}")

    # Save text report
    if args.report:
        with open(args.report, 'w') as f:
            f.write(report_text)
        print(f"Text report saved to: {args.report}")

    # Exit with appropriate code
    if results['summary']['toad_found_count'] > 0:
        print("\n✓ SUCCESS - Toad found in one or more ROMs!")
        sys.exit(0)
    else:
        print("\n✗ No Toad found in any test ROMs")
        sys.exit(1)


if __name__ == '__main__':
    main()
