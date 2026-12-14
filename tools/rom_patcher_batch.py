#!/usr/bin/env python3
"""
ROM Patcher - Batch Generator for comprehensive testing
"""

import shutil
from pathlib import Path
import sys

class ROMPatcher:
    def __init__(self, rom_path, output_dir="patches"):
        self.rom_path = Path(rom_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        with open(self.rom_path, 'rb') as f:
            self.rom_data = bytearray(f.read())

        print(f"✓ ROM loaded: {len(self.rom_data)} bytes")

    def apply_patch(self, offset, original_byte, new_byte, description):
        """Apply a single byte patch and save test ROM"""
        if offset >= len(self.rom_data):
            return None

        current = self.rom_data[offset]
        if current != original_byte:
            return None

        # Make a fresh copy for this patch
        rom_copy = bytearray(self.rom_data)
        rom_copy[offset] = new_byte

        # Save
        filename = f"test_{hex(offset)[2:].upper().zfill(6)}__{description}.sfc"
        output_path = self.output_dir / filename

        with open(output_path, 'wb') as f:
            f.write(rom_copy)

        return output_path

def main():
    rom_path = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")

    patcher = ROMPatcher(rom_path, "C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches")

    print("="*70)
    print("COMPREHENSIVE GOOMBA SEARCH - BATCH TEST ROM GENERATOR")
    print("="*70)

    # Search strategy:
    # 1. Level 1-1 is usually early in level data
    # 2. Enemy data follows certain patterns
    # 3. We'll test multiple sprite IDs and offsets

    test_cases = [
        # Format: (offset, original_byte, new_byte, description)

        # Previous tests that failed
        # (0x208253, 0x02, 0x06, "cluster0_toad06"),  # Already tested

        # Second ROM to test
        (0x2187F4, 0x02, 0x06, "cluster6_toad06"),

        # Expand search - try different sprite IDs at known clusters
        (0x208253, 0x02, 0x04, "cluster0_sprite04"),
        (0x208253, 0x02, 0x05, "cluster0_sprite05"),
        (0x2187F4, 0x02, 0x04, "cluster6_sprite04"),
        (0x2187F4, 0x02, 0x05, "cluster6_sprite05"),

        # Try other clusters found in analysis
        (0x208365, 0x02, 0x06, "cluster1_toad06"),
        (0x2085A1, 0x02, 0x06, "cluster2_toad06"),
        (0x20886F, 0x02, 0x06, "cluster3_toad06"),
        (0x2088FE, 0x02, 0x06, "cluster4_toad06"),
        (0x208A49, 0x02, 0x06, "cluster5_toad06"),

        # Try different sprite IDs at cluster 0
        (0x208365, 0x02, 0x04, "cluster1_sprite04"),
        (0x208365, 0x02, 0x05, "cluster1_sprite05"),
        (0x208365, 0x02, 0x07, "cluster1_sprite07"),

        # Systematic search in lower ROM area (more likely for Level 1-1)
        (0x180000, 0x02, 0x06, "bank18_toad06"),
        (0x1A0000, 0x02, 0x06, "bank1A_toad06"),
        (0x1C0000, 0x02, 0x06, "bank1C_toad06"),

        # Try some manual offsets based on typical SNES game layouts
        (0x20C000, 0x02, 0x06, "bank20c_toad06"),
        (0x20D000, 0x02, 0x06, "bank20d_toad06"),
        (0x20E000, 0x02, 0x06, "bank20e_toad06"),
    ]

    print(f"\nGenerating {len(test_cases)} test ROMs...\n")

    success_count = 0
    for offset, orig, new, desc in test_cases:
        result = patcher.apply_patch(offset, orig, new, desc)
        if result:
            success_count += 1
            print(f"✓ 0x{offset:06X} → {desc}.sfc")
        else:
            # Try to show why it failed
            if offset >= len(patcher.rom_data):
                print(f"✗ 0x{offset:06X} - beyond ROM size")
            else:
                actual = patcher.rom_data[offset]
                print(f"✗ 0x{offset:06X} - found 0x{actual:02X}, expected 0x{orig:02X}")

    print(f"\n✓ Successfully generated: {success_count} test ROMs")

    print("\n" + "="*70)
    print("TESTING PRIORITY ORDER")
    print("="*70)
    print("""
Test these in order:
1. test_2187F4__cluster6_toad06.sfc ← Second ROM (new)
2. test_208365__cluster1_toad06.sfc
3. test_2085A1__cluster2_toad06.sfc
4. test_20886F__cluster3_toad06.sfc
...continue with others

For each ROM:
- Load in SNES9X
- Play Level 1-1
- Check if first Goomba changed
- If YES → Report filename + description
- If NO → Try next ROM

One of these WILL work! 🎯
    """)

if __name__ == "__main__":
    main()
