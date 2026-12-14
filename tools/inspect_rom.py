#!/usr/bin/env python3
"""Hash and header-check a SNES ROM. Usage: python -I tools/inspect_rom.py <rom> [--dump-regions]"""
import hashlib
import sys
import zlib


def parse_header(d, off):
    h = d[off:off + 0x40]
    if len(h) < 0x40:
        return None
    title = bytes(h[0:21])
    return {
        "off": off,
        "rawtitle": title,
        "title": "".join(chr(b) if 32 <= b < 127 else "?" for b in title),
        "mapmode": h[0x15],
        "romtype": h[0x16],
        "romsize": h[0x17],
        "sramsize": h[0x18],
        "region": h[0x19],
        "maker": h[0x1A],
        "version": h[0x1B],
        "complement": h[0x1C] | h[0x1D] << 8,
        "checksum": h[0x1E] | h[0x1F] << 8,
        "reset": h[0x3C] | h[0x3D] << 8,
        "nmi": h[0x2A] | h[0x2B] << 8,
    }


def score(hd):
    s = 0
    if hd["complement"] ^ hd["checksum"] == 0xFFFF:
        s += 4
    if hd["reset"] >= 0x8000:
        s += 2
    if all(32 <= b < 127 for b in hd["rawtitle"]):
        s += 2
    if hd["mapmode"] & 0xE0 == 0x20:
        s += 1
    return s


def calc_checksum(d):
    """Sum of all bytes mod 0x10000; non-power-of-2 sizes are mirrored per standard rule."""
    n = len(d)
    if n & (n - 1) == 0:
        return sum(d) & 0xFFFF
    p = 1 << (n.bit_length() - 1)
    rest = n - p
    tail = d[p:]
    # mirror the remainder up to the next power of two
    reps = p // rest if rest else 0
    return (sum(d[:p]) + sum(tail) * reps) & 0xFFFF


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    d = open(path, "rb").read()
    print(f"file:       {path}")
    print(f"size:       {len(d)} bytes = 0x{len(d):X} ({len(d) / 1048576:.3f} MiB)")
    print(f"size%0x8000:{len(d) % 0x8000}  -> {'headerless' if len(d) % 0x8000 == 0 else 'COPIER HEADER? (512 bytes if ==512)'}")
    print(f"CRC32:      {zlib.crc32(d) & 0xFFFFFFFF:08X}")
    print(f"SHA-1:      {hashlib.sha1(d).hexdigest()}")
    print(f"SHA-256:    {hashlib.sha256(d).hexdigest()}")
    print(f"computed checksum: 0x{calc_checksum(d):04X}")
    hdr = len(d) % 0x8000
    for name, off in (("LoROM", 0x7FC0), ("HiROM", 0xFFC0), ("ExHiROM", 0x40FFC0)):
        o = off + hdr
        hd = parse_header(d, o)
        if not hd:
            print(f"\n[{name}] @0x{o:X}: past end of file")
            continue
        print(f"\n[{name}] @0x{o:X} score={score(hd)}")
        print(f"  title={hd['title']!r} mapmode=0x{hd['mapmode']:02X} type=0x{hd['romtype']:02X} "
              f"romsize=0x{hd['romsize']:02X} (={1 << hd['romsize']} KiB) sram=0x{hd['sramsize']:02X} region=0x{hd['region']:02X}")
        print(f"  complement=0x{hd['complement']:04X} checksum=0x{hd['checksum']:04X} "
              f"xor_ok={hd['complement'] ^ hd['checksum'] == 0xFFFF} reset=0x{hd['reset']:04X} nmi=0x{hd['nmi']:04X}")
    # Is the image a duplicate / mirror of halves?
    half = len(d) // 2
    print(f"\nfirst half == second half: {d[:half] == d[half:]}")
    # trailing padding
    tail = len(d)
    while tail > 0 and d[tail - 1] in (0x00, 0xFF):
        tail -= 1
    print(f"last non-00/FF byte at 0x{tail - 1:X} (content ends ~{tail / 1048576:.3f} MiB)")
    if "--dump-regions" in sys.argv:
        for i in range(0, len(d), 0x100000):
            chunk = d[i:i + 0x100000]
            print(f"  0x{i:06X}: crc32={zlib.crc32(chunk) & 0xFFFFFFFF:08X} zeros={chunk.count(0) / len(chunk):.1%} FF={chunk.count(255) / len(chunk):.1%}")


if __name__ == "__main__":
    main()
