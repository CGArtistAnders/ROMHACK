#!/usr/bin/env python3
"""
SMB SNES ROM Analyzer
Finds enemy sprites, text locations, and ROM structure
"""

import struct
import sys
from pathlib import Path

class SMBSNESAnalyzer:
    def __init__(self, rom_path):
        self.rom_path = Path(rom_path)
        self.rom_data = None
        self.load_rom()

    def load_rom(self):
        """Load ROM into memory"""
        if not self.rom_path.exists():
            print(f"ERROR: ROM not found at {self.rom_path}")
            sys.exit(1)

        with open(self.rom_path, 'rb') as f:
            self.rom_data = f.read()

        print(f"✓ ROM loaded: {len(self.rom_data)} bytes")
        print(f"  Format: {self._get_rom_type()}")

    def _get_rom_type(self):
        """Determine HiROM vs LoROM"""
        # Check for SNES header
        if len(self.rom_data) > 0xFFC0:
            # Try HiROM header
            header = self.rom_data[0xFFC0:0xFFD0]
            if header[0] < 0x50:  # Title start byte check
                return "HiROM"

        if len(self.rom_data) > 0x7FC0:
            # Try LoROM header
            header = self.rom_data[0x7FC0:0x7FD0]
            if header[0] < 0x50:
                return "LoROM"

        return "Unknown"

    def search_pattern(self, pattern, start=0, end=None):
        """Search ROM for byte pattern"""
        if end is None:
            end = len(self.rom_data)

        results = []
        pattern_bytes = bytes(pattern)

        for i in range(start, end - len(pattern)):
            if self.rom_data[i:i+len(pattern)] == pattern_bytes:
                results.append(i)

        return results

    def find_level_data(self):
        """Find Level 1-1 enemy data location"""
        print("\n" + "="*60)
        print("SEARCHING FOR LEVEL 1-1 DATA")
        print("="*60)

        # Common SMB SNES patterns:
        # Goombas are type 02, often appear early in enemy lists
        # Look for sequences like: 02 XX YY (type, x, y)

        print("\n[1] Searching for Goomba sprite patterns (type=02)...")

        # Search for byte 02 (likely Goomba) followed by reasonable coordinates
        goomba_locations = []

        for i in range(len(self.rom_data) - 2):
            if self.rom_data[i] == 0x02:
                # Check if next bytes look like coordinates
                next_byte = self.rom_data[i+1]
                # Reasonable position values (between 0x00-0xFF)
                if 0x00 <= next_byte <= 0xFF:
                    goomba_locations.append(i)

        print(f"   Found {len(goomba_locations)} potential Goomba locations")

        # Show first few
        print("\n   First 20 occurrences:")
        for idx, loc in enumerate(goomba_locations[:20]):
            # Show context (5 bytes before and after)
            start = max(0, loc - 5)
            end = min(len(self.rom_data), loc + 10)
            context = self.rom_data[start:end]
            hex_str = ' '.join(f'{b:02X}' for b in context)
            offset_note = f"(offset: 0x{loc:06X})"
            print(f"      [{idx:2d}] {hex_str:40s} {offset_note}")

        return goomba_locations

    def find_text_data(self):
        """Find text strings in ROM"""
        print("\n" + "="*60)
        print("SEARCHING FOR TEXT DATA")
        print("="*60)

        # Look for "Hej" or other recognizable text
        print("\n[1] Searching for 'H' character (0x48)...")

        h_locations = self.search_pattern([0x48])
        print(f"    Found {len(h_locations)} 'H' characters")

        # Show first few with ASCII context
        print("\n    First 10 occurrences with context:")
        for idx, loc in enumerate(h_locations[:10]):
            start = max(0, loc - 2)
            end = min(len(self.rom_data), loc + 20)

            hex_str = ' '.join(f'{b:02X}' for b in self.rom_data[start:end])
            # Try to decode as ASCII (lossy)
            try:
                ascii_str = ''.join(chr(b) if 32 <= b < 127 else '.'
                                   for b in self.rom_data[start:end])
            except:
                ascii_str = "[binary]"

            offset_note = f"0x{loc:06X}"
            print(f"      [{idx}] {offset_note:10s} {hex_str:45s} | {ascii_str}")

    def analyze_rom_structure(self):
        """Analyze overall ROM structure"""
        print("\n" + "="*60)
        print("ROM STRUCTURE ANALYSIS")
        print("="*60)

        print(f"\nROM Size: {len(self.rom_data)} bytes (0x{len(self.rom_data):06X})")

        # Banks in HiROM are $C0-$FF (or higher)
        print("\nHiROM Bank Layout:")
        print("  Bank $00-$7F: 32KB banks")
        print("  Bank $80-$FF: Mirror of $00-$7F")
        print("  Bank $C0+:    Typically used for game code/data")

        # Look for common SNES signatures
        print("\nSearching for SNES signatures...")

        # NMI vector location (at 0xFFEA in HiROM)
        if len(self.rom_data) > 0xFFEA:
            nmi_addr = struct.unpack('<H', self.rom_data[0xFFEA:0xFFEC])[0]
            print(f"  NMI vector: 0x{nmi_addr:04X}")

        # Look for music/sound data
        print("\nSearching for audio data markers...")

        # SPC700 signature search
        spc_locs = self.search_pattern([0x1D, 0x00, 0x03])  # Common SPC header
        print(f"  Possible audio blocks: {len(spc_locs)}")

    def generate_report(self):
        """Generate full analysis report"""
        print("\n" + "="*70)
        print(" "*15 + "SMB SNES ROM ANALYSIS REPORT")
        print("="*70)

        self.analyze_rom_structure()
        goomba_locs = self.find_level_data()
        self.find_text_data()

        print("\n" + "="*70)
        print("NEXT STEPS")
        print("="*70)
        print("""
1. The first few Goomba locations are likely in Level 1-1 data
2. The pattern 02 XX YY probably means: type=02, x=XX, y=YY
3. Try changing first occurrence from 02 to 06 (Toad) and test

For testing:
  - Change byte at first Goomba location from 0x02 to 0x06
  - Run in SNES9X emulator
  - If Goomba becomes Toad = SUCCESS!
  - Then work on dialogue system

Questions for game designer:
  - Should Toad replace JUST the first Goomba, or all Goombas?
  - Should dialogue appear instantly or after delay?
  - Should player be able to skip dialogue?
        """)

def main():
    rom_path = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")

    analyzer = SMBSNESAnalyzer(rom_path)
    analyzer.generate_report()

if __name__ == "__main__":
    main()
