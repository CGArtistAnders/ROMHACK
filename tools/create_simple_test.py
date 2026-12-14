#!/usr/bin/env python3
"""
Create a simple, obviously-different test ROM
Make a large, visible change to verify patching works
"""

from pathlib import Path
import shutil

def create_simple_test():
    """Create a test with an obvious block change"""

    original = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")
    output = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches/SIMPLE_TEST_obvious_change.sfc")

    # Read original
    with open(original, 'rb') as f:
        rom_data = bytearray(f.read())

    print(f"Original size: {len(rom_data)} bytes\n")

    # Make an obvious change: fill a 100-byte block with 0xFF
    test_offset = 0x208300  # Near where we were testing

    print(f"Making test change:")
    print(f"  Offset: 0x{test_offset:06X}")
    print(f"  Change: 100 bytes → all 0xFF")
    print(f"  Purpose: Verify patching mechanism works\n")

    # Show before
    print("Before:")
    before = rom_data[test_offset:test_offset+10]
    print(f"  0x{test_offset:06X}: {' '.join(f'{b:02X}' for b in before)} ...\n")

    # Make change
    for i in range(100):
        rom_data[test_offset + i] = 0xFF

    # Show after
    print("After:")
    after = rom_data[test_offset:test_offset+10]
    print(f"  0x{test_offset:06X}: {' '.join(f'{b:02X}' for b in after)} ...\n")

    # Save
    with open(output, 'wb') as f:
        f.write(rom_data)

    print(f"✅ Saved: {output.name}")
    print(f"\nTo test this:")
    print("  1. Load this ROM in SNES9X")
    print("  2. If it crashes or shows glitches = change worked")
    print("  3. If it plays normally = change didn't affect gameplay\n")

    return output

def create_text_change():
    """Create a test that changes visible text"""

    original = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")
    output = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches/SIMPLE_TEST_text_change.sfc")

    with open(original, 'rb') as f:
        rom_data = bytearray(f.read())

    # Look for "SNES" text which appears in the header
    # If we can find and change it, that proves patching works

    # Search for the string "Super Mario Bros" or similar
    search_string = b"SUPER MARIO BROS"

    offset = rom_data.find(search_string)

    if offset >= 0:
        print(f"Found text at offset 0x{offset:06X}: {search_string}")
        print(f"Changing to: TEST TEST TEST TEST\n")

        # Replace with different text
        replacement = b"TEST TEST TEST TEST"
        for i, byte in enumerate(replacement):
            rom_data[offset + i] = byte

        with open(output, 'wb') as f:
            f.write(rom_data)

        print(f"✅ Saved: {output.name}")
        return output
    else:
        print("Could not find text to modify")
        return None

if __name__ == "__main__":
    print("="*70)
    print("CREATING SIMPLE TEST ROMS")
    print("="*70 + "\n")

    create_simple_test()
    print("\n" + "="*70 + "\n")
    result = create_text_change()
