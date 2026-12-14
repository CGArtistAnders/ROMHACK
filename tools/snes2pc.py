#!/usr/bin/env python3
"""SNES <-> file offset conversion for headerless ROMs (up to 4 MiB).

  python -I tools/snes2pc.py lorom 04:C369     -> file offset
  python -I tools/snes2pc.py hirom C0:8000
  python -I tools/snes2pc.py pc hirom 0x219300 -> SNES address (offset is hex, 0x optional)
Import: snes_to_pc(mode, addr), pc_to_snes(mode, off)
"""
import sys

MAX_PC = 0x400000


def snes_to_pc(mode, addr):
    if not 0 <= addr <= 0xFFFFFF:
        raise ValueError(f"address out of range: {addr:#x}")
    bank, off = (addr >> 16) & 0xFF, addr & 0xFFFF
    if bank in (0x7E, 0x7F):
        raise ValueError("banks $7E-$7F are WRAM, not ROM")
    if mode == "lorom":
        if off < 0x8000:
            raise ValueError("LoROM: offset < $8000 is not ROM")
        return ((bank & 0x7F) << 15) | (off & 0x7FFF)
    if mode == "hirom":
        if (bank & 0x7F) < 0x40 and off < 0x8000:
            raise ValueError("HiROM: $00-$3F:0000-7FFF is not ROM")
        return ((bank & 0x3F) << 16) | off
    raise ValueError(f"unknown mode {mode!r} (use lorom or hirom)")


def pc_to_snes(mode, pc):
    if not 0 <= pc < MAX_PC:
        raise ValueError(f"file offset out of range (0..{MAX_PC - 1:#x}): {pc:#x}")
    if mode == "lorom":
        bank = pc >> 15
        if bank >= 0x7E:  # $7E/$7F are WRAM; use the $FE/$FF mirror
            bank |= 0x80
        return (bank << 16) | 0x8000 | (pc & 0x7FFF)
    if mode == "hirom":
        return (0xC0 | (pc >> 16)) << 16 | (pc & 0xFFFF)  # $C0+ mirror
    raise ValueError(f"unknown mode {mode!r} (use lorom or hirom)")


def parse(s):
    s = s.replace("$", "").replace(":", "")
    return int(s, 16)


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if len(a) == 3 and a[0] == "pc":
            print(f"${pc_to_snes(a[1].lower(), parse(a[2])):06X}")
        elif len(a) == 2:
            print(f"0x{snes_to_pc(a[0].lower(), parse(a[1])):06X}")
        else:
            sys.exit(__doc__)
    except ValueError as e:
        sys.exit(f"error: {e}")
