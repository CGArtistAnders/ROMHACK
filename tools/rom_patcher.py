#!/usr/bin/env python3
"""
ROM Patcher - Create test patches to find correct offsets
"""

import shutil
from pathlib import Path
import sys

class ROMPatcher:
    def __init__(self, rom_path, output_dir="patches"):
        self.rom_path = Path(rom_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        if not self.rom_path.exists():
            print(f"ERROR: ROM not found at {self.rom_path}")
            sys.exit(1)

        with open(self.rom_path, 'rb') as f:
            self.rom_data = bytearray(f.read())

        print(f"✓ ROM loaded: {len(self.rom_data)} bytes")

    def apply_patch(self, offset, original_byte, new_byte, description):
        """
        Apply a single byte patch and save test ROM
        """
        if offset >= len(self.rom_data):
            print(f"ERROR: Offset 0x{offset:06X} beyond ROM size!")
            return None

        # Verify original byte matches
        current = self.rom_data[offset]
        if current != original_byte:
            print(f"⚠ WARNING: At offset 0x{offset:06X}")
            print(f"   Expected: 0x{original_byte:02X}")
            print(f"   Found:    0x{current:02X}")
            return None

        # Apply patch
        self.rom_data[offset] = new_byte

        # Save patched ROM
        filename = f"test_{hex(offset)[2:].upper().zfill(6)}__{description}.sfc"
        output_path = self.output_dir / filename

        with open(output_path, 'wb') as f:
            f.write(self.rom_data)

        print(f"✓ Patched: 0x{offset:06X} ({original_byte:02X} → {new_byte:02X})")
        print(f"  Output: {filename}")
        print(f"  Test: Load in SNES9X and check Level 1-1")

        return output_path

    def create_batch_patches(self, test_cases):
        """
        Create multiple test ROMs to quickly find correct offset
        """
        print("\n" + "="*70)
        print("CREATING BATCH TEST PATCHES")
        print("="*70)

        results = []
        for offset, orig, new, desc in test_cases:
            print(f"\nTest case: {desc}")
            result = self.apply_patch(offset, orig, new, desc)
            if result:
                results.append(result)

        return results

def main():
    rom_path = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")

    patcher = ROMPatcher(rom_path, "C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches")

    print("\n" + "="*70)
    print("SMB SNES GOOMBA-TO-TOAD PATCH GENERATOR")
    print("="*70)

    # Based on clusters found earlier, test key offsets
    # We'll change Goomba (0x02) to different potential Toad IDs

    test_cases = [
        # Format: (offset, original_byte, new_byte, description)
        # Test the clusters we found - change 0x02 to different values

        (0x208253, 0x02, 0x06, "cluster0_toad06"),
        (0x208253, 0x02, 0x07, "cluster0_toad07"),
        (0x208253, 0x02, 0x08, "cluster0_toad08"),

        (0x2187F4, 0x02, 0x06, "cluster6_toad06"),
        (0x2187F4, 0x02, 0x07, "cluster6_toad07"),

        # Also try some manual offsets based on common level data layouts
        (0x200000, 0x02, 0x06, "bank_start_toad06"),
    ]

    print("\nGenerating test patches...")
    print("After each test:")
    print("  1. Load patched ROM in SNES9X")
    print("  2. Start Level 1-1")
    print("  3. If first enemy looks different = FOUND IT!")
    print("  4. Report back with results")

    patcher.create_batch_patches(test_cases)

    print("\n" + "="*70)
    print("NEXT STEP")
    print("="*70)
    print("""
Test these ROMs in SNES9X:
1. patches/test_*.sfc files
2. Load each in emulator
3. Play Level 1-1
4. Check if first Goomba changed to different sprite
5. Report which one worked!

Once you find which one works:
- I'll create the final ASAR patch
- Implement dialogue system
- Final polish and testing
    """)

if __name__ == "__main__":
    main()
