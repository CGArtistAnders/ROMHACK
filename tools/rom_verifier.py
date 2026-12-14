#!/usr/bin/env python3
"""
ROM Verifier - Compare test ROMs to original and identify changes
Helps us verify which ROM has the desired sprite change
"""

from pathlib import Path
import os
from collections import defaultdict

class ROMVerifier:
    def __init__(self, original_rom_path):
        self.original_path = Path(original_rom_path)

        with open(self.original_path, 'rb') as f:
            self.original_data = f.read()

        print(f"✓ Original ROM loaded: {len(self.original_data)} bytes")

    def compare_rom(self, test_rom_path):
        """Compare test ROM to original and identify changes"""
        test_path = Path(test_rom_path)

        if not test_path.exists():
            return None

        with open(test_path, 'rb') as f:
            test_data = f.read()

        if len(test_data) != len(self.original_data):
            print(f"⚠ Size mismatch: {len(test_data)} vs {len(self.original_data)}")
            return None

        # Find all differences
        differences = []
        for i in range(len(self.original_data)):
            if self.original_data[i] != test_data[i]:
                differences.append({
                    'offset': i,
                    'original': self.original_data[i],
                    'modified': test_data[i]
                })

        return differences

    def analyze_test_roms(self, patches_dir):
        """Analyze all test ROMs in a directory"""
        patches_path = Path(patches_dir)
        test_files = sorted(patches_path.glob('test_*.sfc'))

        print(f"\nFound {len(test_files)} test ROMs to analyze\n")
        print("="*80)
        print("ROM COMPARISON RESULTS")
        print("="*80)

        results = {}

        for test_rom in test_files:
            differences = self.compare_rom(test_rom)

            if differences is None:
                print(f"\n✗ {test_rom.name}")
                print("   Could not compare (size mismatch?)")
                continue

            if len(differences) == 0:
                print(f"\n✗ {test_rom.name}")
                print("   NO CHANGES (identical to original)")
                continue

            if len(differences) == 1:
                # Probably our intentional patch
                diff = differences[0]
                offset = diff['offset']
                orig = diff['original']
                new = diff['modified']

                # Extract ROM name hint
                rom_name = test_rom.name.replace('test_', '').replace('.sfc', '')

                print(f"\n✓ {test_rom.name}")
                print(f"   Change: 1 byte")
                print(f"   Offset: 0x{offset:06X}")
                print(f"   Change: 0x{orig:02X} → 0x{new:02X}")
                print(f"   Description: {rom_name}")

                results[test_rom.name] = {
                    'offset': offset,
                    'original': orig,
                    'modified': new,
                    'changes': 1,
                    'valid': True
                }

            else:
                # Multiple changes - unexpected
                print(f"\n⚠ {test_rom.name}")
                print(f"   Unexpected changes: {len(differences)} bytes")
                for i, diff in enumerate(differences[:5]):  # Show first 5
                    print(f"      [{i}] 0x{diff['offset']:06X}: {diff['original']:02X} → {diff['modified']:02X}")
                if len(differences) > 5:
                    print(f"      ... and {len(differences)-5} more")

                results[test_rom.name] = {
                    'changes': len(differences),
                    'valid': False
                }

        return results

    def generate_report(self, results):
        """Generate testing report"""
        print("\n" + "="*80)
        print("TESTING REPORT & RECOMMENDATIONS")
        print("="*80)

        valid_tests = {k: v for k, v in results.items() if v.get('valid')}

        print(f"\nTotal test ROMs analyzed: {len(results)}")
        print(f"Valid single-patch ROMs: {len(valid_tests)}")

        if not valid_tests:
            print("\n⚠ No valid test ROMs found!")
            return

        # Group by offset
        by_offset = defaultdict(list)
        for rom_name, data in valid_tests.items():
            by_offset[data['offset']].append((rom_name, data))

        print(f"\nGrouped by offset: {len(by_offset)} unique offsets")

        for offset in sorted(by_offset.keys()):
            roms = by_offset[offset]
            print(f"\n  Offset 0x{offset:06X}:")
            for rom_name, data in roms:
                print(f"    - {rom_name}")
                print(f"      {data['original']:02X} → {data['modified']:02X}")

        # Recommendations
        print("\n" + "="*80)
        print("RECOMMENDED TESTING STRATEGY")
        print("="*80)

        # Count how many test each offset
        offset_counts = defaultdict(int)
        for rom_name, data in valid_tests.items():
            offset_counts[data['offset']] += 1

        # Sort by number of variants (most variants = most likely?)
        sorted_offsets = sorted(offset_counts.items(), key=lambda x: x[1], reverse=True)

        print("\nTest these offsets in order (more variants = higher priority):\n")

        for idx, (offset, count) in enumerate(sorted_offsets, 1):
            roms = by_offset[offset]
            print(f"{idx}. Offset 0x{offset:06X} ({count} test variants):")

            # Show all variants at this offset
            for rom_name, data in sorted(roms):
                sprite_id = data['modified']
                print(f"   • {rom_name}")
                print(f"     → Sprite ID: 0x{sprite_id:02X}")

            # Show context around this offset in original
            context_start = max(0, offset - 10)
            context_end = min(len(self.original_data), offset + 20)
            context = self.original_data[context_start:context_end]

            hex_str = ' '.join(f'{b:02X}' for b in context)
            print(f"   Context: ...{hex_str}...")
            print()

        print("="*80)
        print("NEXT STEPS")
        print("="*80)
        print("""
1. Test ROMs starting with Offset 1 (most variants)
2. When one succeeds, I'll:
   - Confirm the offset
   - Confirm the sprite ID
   - Create final ASAR patch
   - Implement dialogue system

Expected: One of these offsets will show the first Goomba changed! 🎯
        """)

def main():
    original_rom = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")
    patches_dir = "C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches"

    verifier = ROMVerifier(original_rom)
    results = verifier.analyze_test_roms(patches_dir)
    verifier.generate_report(results)

if __name__ == "__main__":
    main()
