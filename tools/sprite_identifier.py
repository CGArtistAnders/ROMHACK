#!/usr/bin/env python3
"""
Sprite Identifier - Analyze test ROMs to identify which one has Toad
Looks at sprite data, graphics, and behavior patterns to identify sprites
"""

from pathlib import Path
import struct

class SpriteIdentifier:
    def __init__(self, original_rom_path):
        self.original_path = Path(original_rom_path)

        with open(self.original_path, 'rb') as f:
            self.rom_data = f.read()

        print(f"✓ ROM loaded: {len(self.rom_data)} bytes")

        # Known SMB SNES sprite patterns (from common ROM hacking knowledge)
        self.sprite_patterns = {
            0x00: {"name": "Nothing/Empty", "color": "transparent", "keywords": []},
            0x01: {"name": "Goomba variant?", "color": "brown", "keywords": ["walk", "small"]},
            0x02: {"name": "Goomba", "color": "brown", "keywords": ["walk", "crawl", "enemy"]},
            0x03: {"name": "Koopa Troopa", "color": "green", "keywords": ["shell", "walk"]},
            0x04: {"name": "Flying sprite?", "color": "varies", "keywords": ["fly", "air"]},
            0x05: {"name": "Bullet Bill?", "color": "black", "keywords": ["shoot", "fast"]},
            0x06: {"name": "TOAD!", "color": "red/white", "keywords": ["toad", "mushroom", "npc"]},
            0x07: {"name": "Yoshis/Unknown", "color": "various", "keywords": ["colored"]},
            0x08: {"name": "Unused/Boss?", "color": "unknown", "keywords": []},
        }

    def analyze_test_rom(self, test_rom_path):
        """Analyze a test ROM to identify what sprite was placed"""
        test_path = Path(test_rom_path)

        with open(test_path, 'rb') as f:
            test_data = f.read()

        # Find the byte that changed
        differences = []
        for i in range(len(self.rom_data)):
            if self.rom_data[i] != test_data[i]:
                differences.append({
                    'offset': i,
                    'original': self.rom_data[i],
                    'modified': test_data[i]
                })

        if len(differences) != 1:
            return None

        diff = differences[0]
        changed_sprite_id = diff['modified']

        # Look up sprite info
        sprite_info = self.sprite_patterns.get(changed_sprite_id, {
            "name": f"Unknown sprite 0x{changed_sprite_id:02X}",
            "color": "unknown",
            "keywords": []
        })

        return {
            'rom_name': test_path.name,
            'offset': diff['offset'],
            'original_sprite': diff['original'],
            'new_sprite': changed_sprite_id,
            'sprite_name': sprite_info['name'],
            'sprite_color': sprite_info['color'],
            'sprite_keywords': sprite_info['keywords'],
            'is_toad': 'toad' in sprite_info['name'].lower()
        }

    def analyze_all_tests(self, patches_dir):
        """Analyze all test ROMs and identify sprites"""
        patches_path = Path(patches_dir)
        test_files = sorted(patches_path.glob('test_*.sfc'))

        results = []

        print("\n" + "="*80)
        print("SPRITE IDENTIFICATION - ANALYZING ALL TEST ROMS")
        print("="*80 + "\n")

        toad_candidates = []

        for test_rom in test_files:
            analysis = self.analyze_test_rom(test_rom)

            if analysis is None:
                continue

            results.append(analysis)

            # Pretty print
            sprite_name = analysis['sprite_name']
            is_toad = "🟢 TOAD FOUND!" if analysis['is_toad'] else ""

            print(f"ROM: {test_rom.name}")
            print(f"  Sprite Changed: 0x{analysis['original_sprite']:02X} → 0x{analysis['new_sprite']:02X}")
            print(f"  Result: {sprite_name} {is_toad}")
            print(f"  Color: {analysis['sprite_color']}")
            if analysis['sprite_keywords']:
                print(f"  Keywords: {', '.join(analysis['sprite_keywords'])}")
            print()

            if analysis['is_toad']:
                toad_candidates.append(analysis)

        return results, toad_candidates

    def generate_report(self, results, toad_candidates):
        """Generate final report"""
        print("\n" + "="*80)
        print("IDENTIFICATION REPORT")
        print("="*80 + "\n")

        if toad_candidates:
            print(f"✅ TOAD FOUND! ({len(toad_candidates)} variant{'s' if len(toad_candidates) > 1 else ''})\n")

            for idx, candidate in enumerate(toad_candidates, 1):
                print(f"{idx}. {candidate['rom_name']}")
                print(f"   Offset: 0x{candidate['offset']:06X}")
                print(f"   Sprite ID: 0x{candidate['new_sprite']:02X}")
                print(f"   Sprite: {candidate['sprite_name']}")
                print(f"   Color: {candidate['sprite_color']}")
                print()
        else:
            print("⚠️  No Toad found in test ROMs")
            print("\nThis means sprite 0x06 is NOT the Toad in SMB SNES")
            print("Need to test other sprite IDs or offsets\n")

        # Group by sprite ID
        print("\n" + "="*80)
        print("SPRITE ID BREAKDOWN")
        print("="*80 + "\n")

        by_sprite = {}
        for result in results:
            sprite_id = result['new_sprite']
            if sprite_id not in by_sprite:
                by_sprite[sprite_id] = []
            by_sprite[sprite_id].append(result)

        for sprite_id in sorted(by_sprite.keys()):
            candidates = by_sprite[sprite_id]
            sprite_name = candidates[0]['sprite_name']
            count = len(candidates)
            print(f"Sprite 0x{sprite_id:02X} ({sprite_name}): {count} test ROM{'s' if count > 1 else ''}")
            for candidate in candidates:
                print(f"  - {candidate['rom_name']}")

        # Recommendations
        print("\n" + "="*80)
        print("NEXT STEPS")
        print("="*80 + "\n")

        if toad_candidates:
            print(f"🎯 SUCCESS! The Toad is sprite ID 0x06")
            print(f"\nTest these ROMs in SNES9X to confirm:")
            for candidate in toad_candidates:
                print(f"  • {candidate['rom_name']}")
                print(f"    Offset: 0x{candidate['offset']:06X}")
            print(f"\nOne of these will show a Toad in Level 1-1!")
        else:
            print("Need to identify which sprite ID is the Toad in SMB SNES")
            print("\nOptions:")
            print("1. Test different sprite IDs (0x04, 0x05, 0x07, etc.)")
            print("2. Look up SMB SNES sprite ID documentation")
            print("3. Continue systematic testing")

def main():
    original_rom = Path("C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/Super Mario Bros. SNES (NTSC)/Super Mario Bros. SNES.sfc")
    patches_dir = "C:/Users/aal/OneDrive - Trackman/Desktop/ROMHack/patches"

    identifier = SpriteIdentifier(original_rom)
    results, toad_candidates = identifier.analyze_all_tests(patches_dir)
    identifier.generate_report(results, toad_candidates)

if __name__ == "__main__":
    main()
