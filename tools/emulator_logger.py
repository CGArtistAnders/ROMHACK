#!/usr/bin/env python3
"""
SNES9X Emulator Logger - Capture and analyze sprite loading from SNES9X
Verifies which ROM offset contains the first enemy sprite in Super Mario Bros. SNES
"""

import struct
import subprocess
import time
import os
import sys
import json
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
import threading
import queue

@dataclass
class SpriteData:
    """Represents sprite information"""
    sprite_id: int
    sprite_name: str
    color: str
    keywords: list
    is_enemy: bool
    is_toad: bool


class SpriteDatabase:
    """Database of known SMB SNES sprites"""

    # Based on SMB SNES sprite documentation
    SPRITES = {
        0x00: SpriteData(0x00, "Nothing/Empty", "transparent", [], False, False),
        0x01: SpriteData(0x01, "Goomba variant", "brown", ["walk", "small"], True, False),
        0x02: SpriteData(0x02, "Goomba", "brown", ["walk", "crawl", "enemy"], True, False),
        0x03: SpriteData(0x03, "Koopa Troopa", "green", ["shell", "walk", "enemy"], True, False),
        0x04: SpriteData(0x04, "Flying sprite", "varies", ["fly", "air"], True, False),
        0x05: SpriteData(0x05, "Bullet Bill", "black", ["shoot", "fast", "projectile"], True, False),
        0x06: SpriteData(0x06, "TOAD", "red/white", ["toad", "mushroom", "npc"], False, True),
        0x07: SpriteData(0x07, "Yoshis/Colored", "various", ["colored", "character"], False, False),
        0x08: SpriteData(0x08, "Unused/Boss", "unknown", [], False, False),
        0x09: SpriteData(0x09, "Cheep Cheep", "red", ["fish", "swim", "enemy"], True, False),
        0x0A: SpriteData(0x0A, "Blooper", "pink", ["squid", "water", "enemy"], True, False),
        0x0B: SpriteData(0x0B, "Bomb", "black", ["explosive", "projectile"], True, False),
    }

    @classmethod
    def get_sprite(cls, sprite_id: int) -> SpriteData:
        """Get sprite information by ID"""
        if sprite_id in cls.SPRITES:
            return cls.SPRITES[sprite_id]
        return SpriteData(
            sprite_id,
            f"Unknown sprite 0x{sprite_id:02X}",
            "unknown",
            [],
            False,
            False
        )


class ROMAnalyzer:
    """Analyzes ROM files to extract sprite data"""

    # SMB SNES known memory ranges
    LEVEL_DATA_START = 0x20000  # Approximate start of level data
    SPRITE_DATA_OFFSET = 0x219300  # Where first enemy data likely starts

    def __init__(self, rom_path: str):
        self.rom_path = Path(rom_path)
        self.rom_data = self._load_rom()
        self.rom_size = len(self.rom_data)

    def _load_rom(self) -> bytes:
        """Load ROM file"""
        with open(self.rom_path, 'rb') as f:
            return f.read()

    def get_sprite_at_offset(self, offset: int) -> SpriteData:
        """Get sprite ID at given offset"""
        if offset >= self.rom_size:
            return SpriteDatabase.get_sprite(0x00)
        sprite_id = self.rom_data[offset]
        return SpriteDatabase.get_sprite(sprite_id)

    def analyze_level_data(self, start_offset: int = None) -> dict:
        """Analyze level data for sprite information"""
        if start_offset is None:
            start_offset = self.SPRITE_DATA_OFFSET

        analysis = {
            'rom_path': str(self.rom_path),
            'rom_size': self.rom_size,
            'analysis_start_offset': start_offset,
            'first_enemy': None,
            'first_toad': None,
            'sprite_sequence': []
        }

        # Scan for first non-empty sprite
        for offset in range(start_offset, min(start_offset + 0x1000, self.rom_size)):
            sprite = self.get_sprite_at_offset(offset)

            if sprite.sprite_id != 0x00:  # Non-empty
                # Check if this looks like a valid sprite ID
                if 0x01 <= sprite.sprite_id <= 0x0B:
                    analysis['sprite_sequence'].append({
                        'offset': offset,
                        'offset_hex': f"0x{offset:06X}",
                        'sprite_id': sprite.sprite_id,
                        'sprite_id_hex': f"0x{sprite.sprite_id:02X}",
                        'sprite_name': sprite.sprite_name,
                        'is_enemy': sprite.is_enemy,
                        'is_toad': sprite.is_toad,
                    })

                    if analysis['first_enemy'] is None and sprite.is_enemy:
                        analysis['first_enemy'] = analysis['sprite_sequence'][-1]

                    if analysis['first_toad'] is None and sprite.is_toad:
                        analysis['first_toad'] = analysis['sprite_sequence'][-1]

                    if len(analysis['sprite_sequence']) >= 20:
                        break

        return analysis

    def find_sprite_offset(self, target_sprite_id: int, start_offset: int = None) -> list:
        """Find all offsets of a specific sprite ID"""
        if start_offset is None:
            start_offset = self.SPRITE_DATA_OFFSET

        offsets = []
        for offset in range(start_offset, min(start_offset + 0x2000, self.rom_size)):
            if self.rom_data[offset] == target_sprite_id:
                offsets.append({
                    'offset': offset,
                    'offset_hex': f"0x{offset:06X}",
                })

        return offsets

    def compare_roms(self, other_rom_path: str) -> dict:
        """Compare this ROM with another ROM"""
        other_analyzer = ROMAnalyzer(other_rom_path)

        if len(self.rom_data) != len(other_analyzer.rom_data):
            return {
                'status': 'error',
                'message': f"ROM sizes differ: {self.rom_size} vs {other_analyzer.rom_size}",
            }

        differences = []
        for i in range(self.rom_size):
            if self.rom_data[i] != other_analyzer.rom_data[i]:
                differences.append({
                    'offset': i,
                    'offset_hex': f"0x{i:06X}",
                    'original_byte': self.rom_data[i],
                    'original_hex': f"0x{self.rom_data[i]:02X}",
                    'modified_byte': other_analyzer.rom_data[i],
                    'modified_hex': f"0x{other_analyzer.rom_data[i]:02X}",
                    'original_sprite': SpriteDatabase.get_sprite(self.rom_data[i]),
                    'modified_sprite': SpriteDatabase.get_sprite(other_analyzer.rom_data[i]),
                })

        return {
            'status': 'success',
            'rom1': str(self.rom_path),
            'rom2': str(other_rom_path),
            'difference_count': len(differences),
            'differences': differences[:20],  # First 20 differences
        }


class EmulatorLogger:
    """Manages SNES9X emulator logging and monitoring"""

    def __init__(self, emulator_path: str, rom_path: str, log_dir: str = None):
        self.emulator_path = Path(emulator_path)
        self.rom_path = Path(rom_path)
        self.log_dir = Path(log_dir or "logs")
        self.log_dir.mkdir(exist_ok=True)

        self.process = None
        self.output_queue = queue.Queue()
        self.start_time = None
        self.log_file = None

    def _log(self, message: str, level: str = "INFO"):
        """Write to log file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level}] {message}"

        print(log_line)

        if self.log_file:
            self.log_file.write(log_line + "\n")
            self.log_file.flush()

    def launch_emulator(self, timeout_seconds: int = 30) -> bool:
        """Launch SNES9X emulator with the ROM"""
        if not self.emulator_path.exists():
            self._log(f"Emulator not found: {self.emulator_path}", "ERROR")
            return False

        if not self.rom_path.exists():
            self._log(f"ROM not found: {self.rom_path}", "ERROR")
            return False

        log_filename = f"snes9x_{self.rom_path.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_path = self.log_dir / log_filename

        self.log_file = open(log_path, 'w')

        self._log(f"Starting SNES9X emulator", "INFO")
        self._log(f"Emulator: {self.emulator_path}", "INFO")
        self._log(f"ROM: {self.rom_path}", "INFO")
        self._log(f"Log file: {log_path}", "INFO")

        try:
            # Launch emulator with ROM
            self.process = subprocess.Popen(
                [str(self.emulator_path), str(self.rom_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )

            self.start_time = time.time()
            self._log(f"Process started with PID {self.process.pid}", "INFO")

            # Monitor output for specified timeout
            self._monitor_output(timeout_seconds)

            return True

        except Exception as e:
            self._log(f"Failed to launch emulator: {e}", "ERROR")
            return False

        finally:
            if self.log_file:
                self.log_file.close()

    def _monitor_output(self, timeout_seconds: int):
        """Monitor emulator output"""
        self._log(f"Monitoring output for {timeout_seconds} seconds...", "INFO")

        start_time = time.time()
        frame_count = 0
        level_loaded = False
        first_enemy_found = False

        try:
            while time.time() - start_time < timeout_seconds:
                try:
                    # Try to read from stdout with timeout
                    line = self.process.stdout.readline()

                    if not line:
                        # Check if process is still running
                        if self.process.poll() is not None:
                            self._log("Process terminated", "INFO")
                            break
                        time.sleep(0.1)
                        continue

                    line = line.strip()
                    if line:
                        self._log(f"[EMULATOR] {line}", "DEBUG")

                        # Look for level loaded indicators
                        if "Level" in line or "1-1" in line:
                            level_loaded = True
                            self._log(">>> LEVEL DETECTED <<<", "NOTICE")

                        # Look for enemy/sprite indicators
                        if "enemy" in line.lower() or "sprite" in line.lower():
                            if not first_enemy_found:
                                first_enemy_found = True
                                self._log(">>> FIRST ENEMY SPRITE DETECTED <<<", "NOTICE")

                        frame_count += 1

                except UnicodeDecodeError:
                    continue
                except Exception as e:
                    self._log(f"Error reading output: {e}", "DEBUG")
                    break

        except Exception as e:
            self._log(f"Monitoring error: {e}", "ERROR")

        finally:
            self._log(f"Monitoring completed. Frames captured: {frame_count}", "INFO")
            self._log(f"Level loaded: {level_loaded}", "INFO")
            self._log(f"First enemy detected: {first_enemy_found}", "INFO")

    def stop_emulator(self):
        """Stop the emulator process"""
        if self.process and self.process.poll() is None:
            self._log("Stopping emulator...", "INFO")
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self._log("Emulator stopped", "INFO")


class LogAnalyzer:
    """Analyzes emulator logs and ROM data"""

    def __init__(self, rom_path: str):
        self.rom_analyzer = ROMAnalyzer(rom_path)

    def generate_verification_report(self, test_rom_path: str = None) -> dict:
        """Generate detailed verification report"""
        analysis = self.rom_analyzer.analyze_level_data()

        report = {
            'timestamp': datetime.now().isoformat(),
            'rom_analysis': analysis,
            'summary': {
                'first_enemy': None,
                'first_toad': None,
                'test_result': 'UNKNOWN',
                'sprite_sequences': []
            }
        }

        if analysis['first_enemy']:
            first_enemy = analysis['first_enemy']
            report['summary']['first_enemy'] = {
                'offset': first_enemy['offset_hex'],
                'sprite_id': first_enemy['sprite_id_hex'],
                'sprite_name': first_enemy['sprite_name'],
            }

        if analysis['first_toad']:
            first_toad = analysis['first_toad']
            report['summary']['first_toad'] = {
                'offset': first_toad['offset_hex'],
                'sprite_id': first_toad['sprite_id_hex'],
                'sprite_name': first_toad['sprite_name'],
            }

        # Determine test result based on what the FIRST ENEMY actually is
        if analysis['first_enemy']:
            first_enemy = analysis['first_enemy']
            if first_enemy['sprite_id'] == 0x06:  # Toad
                report['summary']['test_result'] = 'SUCCESS - Toad is first enemy'
            elif first_enemy['sprite_id'] == 0x02:  # Goomba
                report['summary']['test_result'] = 'FAIL - Goomba is still first enemy'
            else:
                report['summary']['test_result'] = f"UNKNOWN - {first_enemy['sprite_name']} is first enemy"
        else:
            report['summary']['test_result'] = 'UNKNOWN - No enemy sprite found'

        # Add sprite sequences
        report['summary']['sprite_sequences'] = analysis['sprite_sequence'][:10]

        return report

    def compare_test_roms(self, original_rom: str, test_rom: str) -> dict:
        """Compare original and test ROM"""
        comparison = self.rom_analyzer.compare_roms(test_rom)

        result = {
            'timestamp': datetime.now().isoformat(),
            'comparison': comparison,
            'analysis': {}
        }

        if comparison['status'] == 'success' and comparison['differences']:
            # Analyze what changed
            diffs = comparison['differences']
            if len(diffs) == 1:
                diff = diffs[0]
                result['analysis']['single_change_detected'] = True
                result['analysis']['changed_offset'] = diff['offset_hex']
                result['analysis']['original_sprite'] = diff['original_hex']
                result['analysis']['modified_sprite'] = diff['modified_hex']

                modified_sprite = SpriteDatabase.get_sprite(diff['modified_byte'])
                result['analysis']['result'] = (
                    'SUCCESS' if modified_sprite.is_toad else 'FAIL'
                )
                result['analysis']['sprite_changed_to'] = modified_sprite.sprite_name

        return result


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='SNES9X Emulator Logger and Sprite Analyzer')
    parser.add_argument('rom', help='Path to ROM file')
    parser.add_argument('--emulator', default=r'C:\Users\aal\OneDrive - Trackman\Desktop\ROMHack\snes9x-1.60-win32-x64\snes9x-x64.exe',
                       help='Path to SNES9X executable')
    parser.add_argument('--timeout', type=int, default=30, help='Timeout in seconds')
    parser.add_argument('--analyze-only', action='store_true', help='Only analyze ROM, do not run emulator')
    parser.add_argument('--compare', help='Compare with another ROM')
    parser.add_argument('--output', help='Output file for JSON report')
    parser.add_argument('--agent-mode', action='store_true', help='Output in agent-friendly format')

    args = parser.parse_args()

    rom_path = Path(args.rom)
    if not rom_path.exists():
        if args.agent_mode:
            print("AGENT_ERROR: ROM not found")
        else:
            print(f"ERROR: ROM not found: {rom_path}")
        sys.exit(1)

    if not args.agent_mode:
        print("="*80)
        print("SNES9X EMULATOR LOGGER AND SPRITE ANALYZER")
        print("="*80)
        print(f"ROM: {rom_path.name}")
        print(f"ROM Path: {rom_path}")
        print("="*80)
        print()

    if args.compare:
        # Compare two ROMs
        analyzer = LogAnalyzer(str(rom_path))
        comparison = analyzer.compare_test_roms(str(rom_path), args.compare)

        if args.agent_mode:
            # Agent-friendly output
            if comparison['status'] == 'success' and comparison['differences']:
                diffs = comparison['differences']
                if len(diffs) == 1:
                    diff = diffs[0]
                    sprite_name = SpriteDatabase.get_sprite(diff['modified_byte']).sprite_name
                    is_toad = sprite_name.lower() == 'toad'
                    result = "SUCCESS" if is_toad else "FAIL"
                    print(f"ROM: {rom_path.name}")
                    print(f"OFFSET: {diff['offset_hex']}")
                    print(f"ORIGINAL_SPRITE: 0x{diff['original_byte']:02X}")
                    print(f"MODIFIED_SPRITE: 0x{diff['modified_byte']:02X}")
                    print(f"SPRITE_NAME: {sprite_name}")
                    print(f"RESULT: {result}")
                else:
                    print(f"ROM: {rom_path.name}")
                    print(f"RESULT: MULTIPLE_CHANGES")
                    print(f"CHANGE_COUNT: {len(diffs)}")
            else:
                print(f"ROM: {rom_path.name}")
                print(f"RESULT: ERROR")
        else:
            print("ROM COMPARISON REPORT")
            print("-"*80)
            print(json.dumps(comparison, indent=2))

        if args.output:
            with open(args.output, 'w') as f:
                json.dump(comparison, f, indent=2)
            if not args.agent_mode:
                print(f"\nReport saved to: {args.output}")

    # Default to analyze-only mode if nothing else specified
    if args.agent_mode and not args.compare:
        args.analyze_only = True

    if args.analyze_only:
        # Analyze ROM only
        analyzer = LogAnalyzer(str(rom_path))
        report = analyzer.generate_verification_report()

        if args.agent_mode:
            # Agent-friendly output format
            summary = report['summary']
            first_enemy = summary.get('first_enemy')
            test_result = summary.get('test_result', 'UNKNOWN')

            print(f"ROM: {rom_path.name}")
            if first_enemy:
                sprite_id = int(first_enemy['sprite_id'], 16) if isinstance(first_enemy['sprite_id'], str) else first_enemy['sprite_id']
                print(f"OFFSET: {first_enemy['offset']}")
                print(f"FIRST_ENEMY_SPRITE_ID: 0x{sprite_id:02X}")
                print(f"FIRST_ENEMY_NAME: {first_enemy['sprite_name']}")
                print(f"RESULT: {test_result}")
            else:
                print(f"OFFSET: UNKNOWN")
                print(f"FIRST_ENEMY_SPRITE_ID: 0x00")
                print(f"FIRST_ENEMY_NAME: UNKNOWN")
                print(f"RESULT: NO_SPRITE_FOUND")
        else:
            print("ROM ANALYSIS REPORT")
            print("-"*80)
            print(json.dumps(report, indent=2))

        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report, f, indent=2)
            if not args.agent_mode:
                print(f"\nReport saved to: {args.output}")

    else:
        # Run emulator with logging
        logger = EmulatorLogger(args.emulator, str(rom_path))
        success = logger.launch_emulator(args.timeout)
        logger.stop_emulator()

        if success:
            # Generate analysis report
            analyzer = LogAnalyzer(str(rom_path))
            report = analyzer.generate_verification_report()

            print("\n" + "="*80)
            print("SPRITE VERIFICATION REPORT")
            print("="*80)
            print(json.dumps(report, indent=2))

            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(report, f, indent=2)
                print(f"\nReport saved to: {args.output}")


if __name__ == '__main__':
    main()
