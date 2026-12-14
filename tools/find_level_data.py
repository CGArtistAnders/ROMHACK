#!/usr/bin/env python3
"""
Find actual Level 1-1 data by looking for enemy list patterns
Strategy: Level data likely has specific structure markers
"""

from pathlib import Path
from collections import defaultdict

class LevelDataFinder:
    def __init__(self, rom_path):
        with open(rom_path, 'rb') as f:
            self.rom = f.read()
        print(f"ROM loaded: {len(self.rom)} bytes\n")

    def find_enemy_sequences(self):
        """Find sequences of repeated 02 bytes (Goomba) with spacing"""
        print("="*70)
        print("SEARCHING FOR ENEMY SEQUENCES")
        print("="*70 + "\n")

        # Look for patterns like: 02 XX XX 02 XX XX
        # Where XX could be position data

        candidates = []

        # Search in likely code areas (early ROM, common for Level 1)
        for start in range(0x10000, min(0x50000, len(self.rom)-20)):
            # Look for byte pattern: 02 at position, then another 02 within 20 bytes
            if self.rom[start] == 0x02:
                # Look for next 02 nearby
                next_02 = None
                for dist in range(2, 30):
                    if start + dist < len(self.rom) and self.rom[start + dist] == 0x02:
                        next_02 = dist
                        break

                if next_02:  # Found two 02s in sequence
                    candidates.append({
                        'offset': start,
                        'distance_to_next': next_02,
                        'context': self.rom[start:start+15]
                    })

        print(f"Found {len(candidates)} potential enemy sequences\n")

        # Group by distance (likely structure size)
        by_distance = defaultdict(list)
        for c in candidates:
            by_distance[c['distance_to_next']].append(c)

        print("Grouped by spacing between 0x02 bytes:\n")
        for dist in sorted(by_distance.keys()):
            count = len(by_distance[dist])
            if count >= 3:  # Only show if at least 3 matches
                print(f"Distance {dist} bytes: {count} sequences")
                # Show first occurrence
                first = by_distance[dist][0]
                hex_str = ' '.join(f'{b:02X}' for b in first['context'])
                print(f"  Example at 0x{first['offset']:06X}: {hex_str}\n")

        return candidates, by_distance

    def find_level_pointers(self):
        """Look for Level 1-1 pointer in pointer tables"""
        print("="*70)
        print("SEARCHING FOR LEVEL POINTER TABLES")
        print("="*70 + "\n")

        # Level pointers are usually in a table
        # Try to find tables by looking for sequential pointers

        print("Searching for 24-bit pointer tables...\n")

        # Try common locations
        search_ranges = [
            (0x20000, 0x20100, "Early code area"),
            (0x20800, 0x20900, "Common data area"),
            (0x21000, 0x21100, "Mid code area"),
        ]

        for start, end, desc in search_ranges:
            print(f"Checking {desc} (0x{start:06X}-0x{end:06X})...")

            # Look for patterns of 3-byte values
            for offset in range(start, end-6, 3):
                # Try to interpret as 24-bit pointers (little endian)
                ptr1 = self.rom[offset] | (self.rom[offset+1] << 8) | (self.rom[offset+2] << 16)
                ptr2 = self.rom[offset+3] | (self.rom[offset+4] << 8) | (self.rom[offset+5] << 16)

                # Pointers should point into ROM
                if 0x20000 <= ptr1 <= 0x400000 and 0x20000 <= ptr2 <= 0x400000:
                    # Check if pointed locations look like level data
                    if self.rom[ptr1] == 0x02:  # First byte is Goomba
                        print(f"  🎯 Possible Level 1-1 pointer at 0x{offset:06X}")
                        print(f"     Points to: 0x{ptr1:06X} (starts with 0x02)")
                        print(f"     Data: {' '.join(f'{b:02X}' for b in self.rom[ptr1:ptr1+10])}\n")

    def analyze_known_offsets(self):
        """Analyze the offsets we already tested"""
        print("="*70)
        print("ANALYSIS OF TESTED OFFSETS")
        print("="*70 + "\n")

        tested = [
            0x208253,
            0x208365,
            0x2187F4,
            0x2085A1,
        ]

        for offset in tested:
            data = self.rom[offset:offset+30]
            hex_str = ' '.join(f'{b:02X}' for b in data)

            # Try to identify what this data is
            if data[0] == 0x02:
                print(f"0x{offset:06X}: {hex_str}")

                # Analyze pattern
                is_assembly = False
                # Common assembly patterns
                if data[1] in [0x43, 0x40, 0x42]:  # Register addresses
                    is_assembly = True

                if is_assembly:
                    print(f"  → Looks like ASSEMBLY CODE (not level data)")
                else:
                    print(f"  → Could be level data\n")

def main():
    rom_path = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")

    finder = LevelDataFinder(rom_path)

    finder.find_enemy_sequences()
    print("\n")
    finder.find_level_pointers()
    print("\n")
    finder.analyze_known_offsets()

    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)
    print("""
Key insights:
1. We found that offset 0x208300 hits graphics/tile data
2. This suggests Level 1-1 data is ELSEWHERE
3. Need to find actual level pointer table

Next steps:
- Look for pointers to 0x02 (Goomba) locations
- Check if any point to Level 1-1
- Test those offsets systematically

SMB SNES likely has:
- Level pointer table (like Level 1-1 → 0x??????)
- Enemy data at that location
- Structure: type, x, y, properties
    """)

if __name__ == "__main__":
    main()
