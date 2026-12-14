#!/usr/bin/env python3
"""
Create a BROAD set of test ROMs covering many potential offsets
Systematic search through early ROM where level data likely lives
"""

from pathlib import Path

class BroadTestGenerator:
    def __init__(self, rom_path):
        with open(rom_path, 'rb') as f:
            self.rom_data = bytearray(f.read())
        print(f"ROM loaded: {len(self.rom_data)} bytes\n")

    def create_test_at_offset(self, offset, new_sprite_id, name_hint):
        """Create test ROM changing byte at offset to new_sprite_id"""

        if offset >= len(self.rom_data):
            return None

        if self.rom_data[offset] != 0x02:
            return None

        # Create modified copy
        rom_copy = bytearray(self.rom_data)
        rom_copy[offset] = new_sprite_id

        filename = f"broad_{hex(offset)[2:].upper().zfill(6)}__{name_hint}.sfc"
        output_path = Path("patches") / filename

        with open(output_path, 'wb') as f:
            f.write(rom_copy)

        return filename

    def generate_broad_test_set(self):
        """Search throughout ROM for 0x02 bytes and create tests"""

        print("="*70)
        print("BROAD TEST SET GENERATOR")
        print("="*70 + "\n")

        print("Searching for all 0x02 bytes in likely level data areas...\n")

        # Focus on early ROM where level data usually lives
        # Try ranges: 0x10000-0x40000

        found_02s = []
        for offset in range(0x10000, min(0x40000, len(self.rom_data))):
            if self.rom_data[offset] == 0x02:
                found_02s.append(offset)

        print(f"Found {len(found_02s)} 0x02 bytes in search range\n")

        # Create tests at selected offsets
        # Strategy: Test every 10th one, plus some specific ones

        test_offsets = []

        # Every 100th offset
        for offset in found_02s[::100]:
            test_offsets.append(offset)

        # Every 1000th offset for broader coverage
        for offset in found_02s[::1000]:
            if offset not in test_offsets:
                test_offsets.append(offset)

        # Specific interesting ones
        for offset in found_02s:
            # If surrounded by data-like bytes (not assembly)
            if offset > 0 and offset < len(self.rom_data) - 10:
                context = self.rom_data[offset:offset+5]
                # Check if looks like data (some variety in bytes)
                unique_bytes = len(set(context))
                if unique_bytes >= 3:  # Some variety
                    if offset not in test_offsets:
                        test_offsets.append(offset)

        print(f"Selected {len(test_offsets)} offsets to test\n")

        # Create tests
        created = 0
        for offset in sorted(test_offsets)[:30]:  # Limit to 30 tests
            # Create test changing to sprite 0x06 (Toad)
            filename = self.create_test_at_offset(offset, 0x06, "toad06")
            if filename:
                print(f"✓ 0x{offset:06X} → {filename}")
                created += 1

        print(f"\nCreated {created} test ROMs")
        return created

def main():
    rom_path = "C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc"

    generator = BroadTestGenerator(rom_path)
    generator.generate_broad_test_set()

    print("\n" + "="*70)
    print("NEXT STEPS")
    print("="*70)
    print("""
New test ROMs created: broad_XXXXXX__toad06.sfc

These cover a wide range of potential offsets for Level 1-1 data.

Strategy:
1. Test these new ROMs one by one
2. Report which one(s) show changes in-game
3. When one works, we'll have the right offset!

Expected: One of these will show first Goomba change! 🎯
    """)

if __name__ == "__main__":
    main()
