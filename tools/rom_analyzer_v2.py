#!/usr/bin/env python3
"""
SMB SNES Level Data Analyzer - v2
More targeted search for actual level enemy data structures
"""

import struct
from pathlib import Path

class SMBLevelAnalyzer:
    def __init__(self, rom_path):
        self.rom_path = Path(rom_path)
        with open(rom_path, 'rb') as f:
            self.rom_data = f.read()
        print(f"✓ ROM loaded: {len(self.rom_data)} bytes")

    def find_enemy_lists(self):
        """
        Find enemy data by looking for patterns:
        - Enemy data usually starts with sprite type (00-7F range)
        - Followed by X, Y coordinates
        - Pattern: TT XX YY XX YY TT ... FF (FF = end marker)
        """
        print("\n" + "="*70)
        print("SEARCHING FOR ENEMY LISTS")
        print("="*70)

        # Look for patterns that might be enemy data:
        # Type byte (00-0F), then coordinate-like values

        candidates = []

        for i in range(0x20000, len(self.rom_data) - 10):  # Start from code area
            byte0 = self.rom_data[i]
            byte1 = self.rom_data[i+1]
            byte2 = self.rom_data[i+2]
            byte3 = self.rom_data[i+3]
            byte4 = self.rom_data[i+4]

            # Look for enemy type patterns:
            # - Type 02 (Goomba): followed by position data
            # - Typical pattern: 02 XX YY 00 00 (or similar)

            if byte0 == 0x02:  # Potential Goomba
                # Check if next bytes look like coordinates (0x00-0xFF)
                if 0x00 <= byte1 <= 0xFF and 0x00 <= byte2 <= 0xFF:
                    candidates.append({
                        'offset': i,
                        'type': byte0,
                        'bytes': [byte0, byte1, byte2, byte3, byte4],
                        'pattern': f"{byte0:02X} {byte1:02X} {byte2:02X} {byte3:02X} {byte4:02X}"
                    })

        print(f"\nFound {len(candidates)} Goomba-type patterns")

        # Filter for clusters (likely level data has multiple enemies close together)
        print("\nLooking for CLUSTERS of enemies (likely level data)...")

        clusters = []
        for i, cand in enumerate(candidates):
            # Check if next few bytes have more enemy-like patterns
            offset = cand['offset']

            # Count how many consecutive "00" or "02" bytes follow
            enemy_count = 0
            check_offset = offset

            while check_offset < len(self.rom_data) and enemy_count < 10:
                if self.rom_data[check_offset] in [0x00, 0x02, 0x03, 0x04]:
                    # Looks like next enemy
                    enemy_count += 1
                    check_offset += 5  # Assume 5 bytes per enemy
                else:
                    break

            if enemy_count >= 3:  # At least 3 enemies = likely level data
                clusters.append({
                    'offset': offset,
                    'enemies': enemy_count,
                    'pattern': cand['pattern']
                })

        print(f"Found {len(clusters)} clusters with 3+ consecutive enemies")

        if clusters:
            print("\nTop candidates for Level 1-1 (first clusters in code area):")
            for idx, cluster in enumerate(clusters[:10]):
                offset = cluster['offset']
                print(f"\n  Cluster {idx}: Offset 0x{offset:06X} ({cluster['enemies']} enemies)")

                # Show the data at this location
                start = offset
                end = min(offset + 50, len(self.rom_data))
                data = self.rom_data[start:end]

                for line_idx in range(0, len(data), 10):
                    hex_line = ' '.join(f'{b:02X}' for b in data[line_idx:line_idx+10])
                    print(f"    0x{start + line_idx:06X}: {hex_line}")

        return clusters

    def search_level_pointers(self):
        """
        SNES games often have level pointer tables
        Look for patterns of 24-bit pointers (3 bytes each)
        """
        print("\n" + "="*70)
        print("SEARCHING FOR LEVEL POINTER TABLES")
        print("="*70)

        # Level pointers often appear in sequences
        # Pattern: XX XX XX YY YY YY ZZ ZZ ZZ (3-byte pointers)

        print("\nSearching for pointer sequences...")

        # Try common locations for level data tables
        # Usually near code area: $C00000-$C10000

        search_start = 0x20000  # Code area in HiROM/LoROM
        search_end = min(0x30000, len(self.rom_data))

        # Look for suspicious jump tables (many 3-byte values in sequence)
        for offset in range(search_start, search_end, 10):
            sequence = self.rom_data[offset:offset+30]

            # Check if this looks like a table of pointers
            if len(sequence) >= 24:
                # Very basic check: pattern of non-zero bytes
                non_zero = sum(1 for b in sequence if b != 0x00)

                if non_zero > 15:
                    print(f"\n  Potential table at 0x{offset:06X}:")

                    # Print as 3-byte pointers
                    for i in range(0, min(24, len(sequence)), 3):
                        ptr = sequence[i:i+3]
                        if len(ptr) == 3:
                            addr = ptr[0] | (ptr[1] << 8) | (ptr[2] << 16)
                            print(f"    0x{offset+i:06X}: {ptr[0]:02X} {ptr[1]:02X} {ptr[2]:02X}  → 0x{addr:06X}")

    def print_recommendations(self):
        """Print next steps for the game designer/programmer"""
        print("\n" + "="*70)
        print("RECOMMENDED NEXT STEPS")
        print("="*70)

        print("""
Based on the clusters found, here's the strategy:

1. VERIFY SPRITE IDs:
   - 0x02 appears to be Goomba
   - Need to find Toad ID (likely 0x06, 0x07, or similar)
   - Test by looking at other sprites in clusters

2. CREATE PATCH:
   - Target: First Goomba at beginning of Level 1-1 data
   - Action: Change 0x02 → 0x06 (or identified Toad ID)
   - Method: Hex edit + ASAR assembly

3. TEST:
   - Load modified ROM in SNES9X
   - Check Level 1-1
   - If first enemy is now a different sprite = SUCCESS

4. DIALOGUE:
   - Once sprite swap works, add text data
   - Create proximity trigger routine
   - Implement message display

Questions for the game designer:
   ✓ Confirmed: Replace FIRST Goomba with Toad
   ? Which Toad sprite to use?
   ? Dialogue trigger distance (pixels)?
   ? Message display duration?
   ? Any animation effects?
        """)

def main():
    rom_path = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")

    analyzer = SMBLevelAnalyzer(rom_path)

    # Run analyses
    clusters = analyzer.find_enemy_lists()
    analyzer.search_level_pointers()
    analyzer.print_recommendations()

if __name__ == "__main__":
    main()
