#!/usr/bin/env python3
"""Tile editor for the SMB1 SNES port (infidelity, 2024).

Game tiles: file 0x300000-0x303FFF, 512 tiles, SNES 4bpp planar, only colour indices 0-3 used
(bitplanes 2/3 are zero and are never touched). 0x300000-0x301FFF = sprites, 0x302000-0x303FFF = backgrounds.

  python -I tools/tile_editor.py                      GUI (opens base/smb_snes_clean.sfc, saves to build/)
  python -I tools/tile_editor.py gui [rom] [out]
  python -I tools/tile_editor.py export sheet.png [rom]   128x256 indexed PNG (values 0-3), 16 tiles wide
  python -I tools/tile_editor.py import sheet.png out.sfc [rom]   write PNG back into a COPY of the ROM
  python -I tools/tile_editor.py selftest

Tilemap mode (SNES BG maps: 16-bit entries vhopppcc cccccccc = tile 10 bits, palette 3, priority, H/V flip):
  python -I tools/tile_editor.py tilemap [options]           GUI map editor
  python -I tools/tile_editor.py maprender out.png [options] render a map to PNG (headless)
  options: --rom ROM  --out OUT.sfc (default build/hack_tilemap.sfc)
           --map OFF | --map-file DUMP [--map OFF-in-file]   --size 32x32|64x32|32x64|64x64
           --tiles OFF | --tiles-file DUMP [--tiles OFF]     --bpp 2|4|8
           --pal OFF (256 BGR555 words, CGRAM layout) | --pal-file CGRAM.bin [--pal OFF] | --preset NAME
  Offsets: plain hex = byte offset in the ROM/file; "$C0:8000" / "$FF5C00" = HiROM CPU address (ROM only).
  For a VRAM dump, VRAM word $2800 = byte offset 0x5000 (x2). Defaults = boot intro screen (confirmed data).
  Map edits on a ROM source are saved into a COPY (refuses the source/base ROM, makes OUT.bak if OUT exists);
  edits on a file source are written back to that file after making FILE.bak once.

The base ROM is never written. Palette colours in the editor are only a preview (NES colour
indices through the ROM's master palette); the real in-game palette is chosen by the game.
"""
import os
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_ROM = os.path.join(ROOT, "base", "smb_snes_clean.sfc")
DEFAULT_OUT = os.path.join(ROOT, "build", "hack_tiles.sfc")
CHR_OFF, N_TILES, TILE_BYTES = 0x300000, 512, 32
MASTER_PAL_OFF = 0x208A14  # 64 x BGR555
SHEET_W = 16  # tiles per row in sheet/PNG
HDR_CHK = 0xFFDC  # complement(2) + checksum(2) in HiROM header

# preview presets: NES colour indices (0-63)
PRESETS = {
    "Mario (sprite)": [0x22, 0x16, 0x27, 0x18],
    "Overworld BG": [0x22, 0x29, 0x1A, 0x0F],
    "Bricks / ground": [0x22, 0x17, 0x27, 0x0F],
    "Goomba / enemy": [0x22, 0x16, 0x27, 0x18],
    "Text / HUD": [0x0F, 0x30, 0x30, 0x0F],
    "Greyscale": [0x0F, 0x00, 0x10, 0x30],
}


# ---------------------------------------------------------------- tile codec
def decode_tile(rom, i):
    """Return 8x8 list of colour indices 0-3 (planes 0,1 only)."""
    b = CHR_OFF + i * TILE_BYTES
    px = []
    for y in range(8):
        p0, p1 = rom[b + 2 * y], rom[b + 2 * y + 1]
        px.append([((p0 >> (7 - x)) & 1) | (((p1 >> (7 - x)) & 1) << 1) for x in range(8)])
    return px


def encode_tile(rom, i, px):
    """Write colour indices into planes 0/1 of tile i. Planes 2/3 are left untouched."""
    b = CHR_OFF + i * TILE_BYTES
    for y in range(8):
        p0 = p1 = 0
        for x in range(8):
            v = px[y][x] & 3
            p0 |= (v & 1) << (7 - x)
            p1 |= (v >> 1) << (7 - x)
        rom[b + 2 * y], rom[b + 2 * y + 1] = p0, p1


def check_tiles(rom):
    """Planes 2/3 must be zero for the 2-colour-bit editing assumption to hold."""
    return all(not any(rom[CHR_OFF + i * TILE_BYTES + 16:CHR_OFF + (i + 1) * TILE_BYTES]) for i in range(N_TILES))


def fix_checksum(rom):
    """Recompute SNES checksum (power-of-2 size) and write complement/checksum to the HiROM header."""
    assert len(rom) & (len(rom) - 1) == 0, "checksum code assumes power-of-two ROM size"
    s = (sum(rom) - sum(rom[HDR_CHK:HDR_CHK + 4]) + 0x1FE) & 0xFFFF  # complement+checksum bytes sum to 0x1FE
    rom[HDR_CHK:HDR_CHK + 4] = struct.pack("<HH", s ^ 0xFFFF, s)
    return s


def nes_rgb(rom, idx):
    w = rom[MASTER_PAL_OFF + 2 * idx] | rom[MASTER_PAL_OFF + 2 * idx + 1] << 8
    return ((w & 31) << 3 | (w & 31) >> 2, (w >> 5 & 31) << 3 | (w >> 5 & 31) >> 2, (w >> 10 & 31) << 3 | (w >> 10 & 31) >> 2)


# ---------------------------------------------------------------- PNG (indexed, pure python)
def sheet_pixels(rom):
    """Whole sheet as rows of indices: 128 wide x 256 tall."""
    rows = [[0] * (SHEET_W * 8) for _ in range(N_TILES // SHEET_W * 8)]
    for i in range(N_TILES):
        tx, ty = (i % SHEET_W) * 8, (i // SHEET_W) * 8
        for y, r in enumerate(decode_tile(rom, i)):
            rows[ty + y][tx:tx + 8] = r
    return rows


def write_png(path, rows, palette):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + bytes(r) for r in rows)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    plte = b"".join(bytes(c) for c in palette)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
                + chunk(b"PLTE", plte) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def read_png_indexed(path):
    """Return (rows of palette indices). Supports colour type 3, bit depth 1/2/4/8, non-interlaced."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, ihdr = 8, b"", None
    while pos < len(data):
        n, t = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif t == b"IDAT":
            idat += body
        pos += 12 + n
    w, h, depth, ctype, _, _, interlace = ihdr
    if ctype != 3 or interlace:
        raise ValueError("PNG must be an indexed-colour (palette) image, not interlaced; "
                         "save as 'indexed / 4 colours' in your editor")
    raw = zlib.decompress(idat)
    stride = (w * depth + 7) // 8
    rows, prev = [], bytearray(stride)
    p = 0
    for _ in range(h):
        ft = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        bpp = max(1, depth // 8)
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if ft == 1:
                line[i] = (line[i] + a) & 255
            elif ft == 2:
                line[i] = (line[i] + b) & 255
            elif ft == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif ft == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        if depth == 8:
            rows.append(list(line[:w]))
        else:
            m = (1 << depth) - 1
            rows.append([(line[(x * depth) // 8] >> (8 - depth - (x * depth) % 8)) & m for x in range(w)])
    return rows


def png_to_rom(rom, path):
    rows = read_png_indexed(path)
    if len(rows) != N_TILES // SHEET_W * 8 or len(rows[0]) != SHEET_W * 8:
        raise ValueError(f"PNG must be {SHEET_W * 8}x{N_TILES // SHEET_W * 8}, got {len(rows[0])}x{len(rows)}")
    if any(v > 3 for r in rows for v in r):
        raise ValueError("PNG uses palette indices above 3; the game tiles only have 4 colours (0-3)")
    for i in range(N_TILES):
        tx, ty = (i % SHEET_W) * 8, (i // SHEET_W) * 8
        encode_tile(rom, i, [rows[ty + y][tx:tx + 8] for y in range(8)])


# ---------------------------------------------------------------- SNES tilemaps
MAP_SIZES = {"32x32": (32, 32), "64x32": (64, 32), "32x64": (32, 64), "64x64": (64, 64)}
DEFAULT_MAP_OUT = os.path.join(ROOT, "build", "hack_tilemap.sfc")
# Quick-load presets for the map editor. Only the intro screen is confirmed (research_notes/tile_graphics_findings.md).
KNOWN_MAPS = {
    "Intro SUPER NINTENDO/MSU1 (confirmed)": dict(map_kind="ROM", map_off="3F5C00", size="32x32", tiles_kind="ROM",
                                                  tiles_off="3F0000", bpp=8, pal_kind="ROM", pal_off="3F6400"),
    "No-MSU copyright screen (UNVERIFIED guess)": dict(map_kind="ROM", map_off="3FEC00", size="32x32", tiles_kind="ROM",
                                                       tiles_off="3FCC00", bpp=4, pal_kind="Preset", preset="Text / HUD"),
    "In-game BG1 from a VRAM dump (choose file)": dict(map_kind="File", map_off="5000", size="64x32", tiles_kind="File",
                                                       tiles_off="2000", bpp=4, pal_kind="Preset", preset="Overworld BG"),
}


def decode_entry(w):
    """16-bit map word -> (tile 0-1023, palette 0-7, priority, hflip, vflip)."""
    return w & 0x3FF, w >> 10 & 7, w >> 13 & 1, w >> 14 & 1, w >> 15 & 1


def encode_entry(tile, pal=0, prio=0, h=0, v=0):
    tile, pal, prio, h, v = int(tile), int(pal), int(prio), int(h), int(v)
    if not (0 <= tile <= 0x3FF and 0 <= pal <= 7 and prio in (0, 1) and h in (0, 1) and v in (0, 1)):
        raise ValueError(f"bad map entry fields tile={tile} pal={pal} prio={prio} h={h} v={v}")
    return tile | pal << 10 | prio << 13 | h << 14 | v << 15


def map_index(x, y, w):
    """Word index of cell (x,y): maps wider/taller than 32 are 32x32 screens stored left-right, then top-bottom."""
    return (x // 32 + (y // 32) * (w // 32)) * 1024 + (y % 32) * 32 + x % 32


class Tilemap:
    """View onto a little-endian SNES tilemap inside a bytearray (ROM or dump). set() writes through."""

    def __init__(self, buf, off, w, h, key="ROM"):
        if (w, h) not in MAP_SIZES.values():
            raise ValueError(f"unsupported map size {w}x{h}")
        if off < 0 or off + 2 * w * h > len(buf):
            raise ValueError(f"tilemap 0x{off:X}+0x{2 * w * h:X} runs past the end of the data (0x{len(buf):X} bytes)")
        self.buf, self.off, self.w, self.h, self.key = buf, off, w, h, key
        self.nbytes = 2 * w * h

    def addr(self, x, y):
        return self.off + 2 * map_index(x, y, self.w)

    def get(self, x, y):
        a = self.addr(x, y)
        return self.buf[a] | self.buf[a + 1] << 8

    def set(self, x, y, word):
        a = self.addr(x, y)
        self.buf[a], self.buf[a + 1] = word & 0xFF, word >> 8 & 0xFF

    def snapshot(self):
        return bytes(self.buf[self.off:self.off + self.nbytes])

    def restore(self, b):
        self.buf[self.off:self.off + len(b)] = b


def decode_tile_bpp(data, off, bpp):
    """8x8 colour indices of a SNES planar tile (2/4/8 bpp). Plane p of row y is at (p//2)*16 + 2y + (p&1).
    Tiles past the end of the data come back blank."""
    px = [[0] * 8 for _ in range(8)]
    if off < 0 or off + 8 * bpp > len(data):
        return px
    for y in range(8):
        pl = [data[off + (p >> 1) * 16 + 2 * y + (p & 1)] for p in range(bpp)]
        for x in range(8):
            v = 0
            for p in range(bpp):
                v |= (pl[p] >> (7 - x) & 1) << p
            px[y][x] = v
    return px


class TileGfx:
    """Tile graphics source: map tile N = data[off + N * 8 * bpp] (off = the BG's character base)."""

    def __init__(self, buf, off, bpp):
        if bpp not in (2, 4, 8):
            raise ValueError("bpp must be 2, 4 or 8")
        self.buf, self.off, self.bpp, self.tb, self.cache = buf, off, bpp, 8 * bpp, {}

    def count(self):
        return max(0, min(1024, (len(self.buf) - self.off) // self.tb))

    def tile(self, i):
        t = self.cache.get(i)
        if t is None:
            t = self.cache[i] = decode_tile_bpp(self.buf, self.off + i * self.tb, self.bpp)
        return t

    def colour_index(self, pal, c):
        """CGRAM index of colour c in map palette pal (0 = transparent -> backdrop colour 0)."""
        if c == 0:
            return 0
        return c if self.bpp == 8 else (pal << self.bpp) + c


def cell_pixels(gfx, word):
    """8 rows of CGRAM indices for one map entry, with flips applied."""
    t, pal, _, h, v = decode_entry(word)
    px = gfx.tile(t)
    rows = px[::-1] if v else px
    return [[gfx.colour_index(pal, c) for c in (r[::-1] if h else r)] for r in rows]


def render_map(tm, gfx):
    """Whole map as rows of CGRAM indices (w*8 x h*8)."""
    rows = [[0] * (tm.w * 8) for _ in range(tm.h * 8)]
    for y in range(tm.h):
        for x in range(tm.w):
            for dy, r in enumerate(cell_pixels(gfx, tm.get(x, y))):
                rows[y * 8 + dy][x * 8:x * 8 + 8] = r
    return rows


def bgr555_rgb(w):
    return tuple((w >> s & 31) << 3 | (w >> s & 31) >> 2 for s in (0, 5, 10))


def cgram_palette(buf, off):
    """256 colours from BGR555 words at buf[off] (CGRAM layout); entries past the end are black."""
    return [bgr555_rgb(buf[off + 2 * i] | buf[off + 2 * i + 1] << 8) if 0 <= off and off + 2 * i + 1 < len(buf)
            else (0, 0, 0) for i in range(256)]


def preset_palette(rom, nes4):
    """256-entry preview palette: every sub-palette repeats the 4 NES preset colours (this game only uses 0-3)."""
    return [nes_rgb(rom, nes4[i & 3]) for i in range(256)]


def parse_offset(s, rom_source=True):
    """Plain hex = byte offset. '$C0:8000' / '$FF5C00' = HiROM CPU address (via tools/snes2pc.py), ROM only."""
    s = str(s).strip()
    if ":" in s or s.startswith("$"):
        if not rom_source:
            raise ValueError(f"{s!r}: use a byte offset for files (VRAM word $2800 = byte 0x5000)")
        if HERE not in sys.path:
            sys.path.append(HERE)  # python -I does not put the script dir on sys.path
        from snes2pc import parse, snes_to_pc
        return snes_to_pc("hirom", parse(s))
    return int(s, 16)


def load_view(rom, c, files):
    """Build (Tilemap, TileGfx, palette) from a config dict (keys as in KNOWN_MAPS plus *_path).
    files caches path -> bytearray so map and tiles taken from one dump share a buffer."""
    def buf(kind, path):
        if kind == "ROM":
            return rom, "ROM"
        if not path:
            raise ValueError("no file chosen for a 'File' source")
        p = os.path.abspath(path)
        if p not in files:
            files[p] = bytearray(open(p, "rb").read())
        return files[p], p

    w, h = MAP_SIZES[c["size"]]
    mb, key = buf(c["map_kind"], c.get("map_path"))
    tm = Tilemap(mb, parse_offset(c["map_off"], c["map_kind"] == "ROM"), w, h, key)
    tb, _ = buf(c["tiles_kind"], c.get("tiles_path"))
    gfx = TileGfx(tb, parse_offset(c["tiles_off"], c["tiles_kind"] == "ROM"), int(c["bpp"]))
    if c["pal_kind"] == "Preset":
        pal = preset_palette(rom, PRESETS[c.get("preset") or "Greyscale"])
    else:
        pb, _ = buf(c["pal_kind"], c.get("pal_path"))
        pal = cgram_palette(pb, parse_offset(c["pal_off"], c["pal_kind"] == "ROM"))
    return tm, gfx, pal


def backup_once(path):
    """Copy path to path.bak unless that backup already exists (keeps the oldest version). Returns bak or None."""
    bak = path + ".bak"
    if os.path.exists(path) and not os.path.exists(bak):
        shutil.copyfile(path, bak)
        return bak
    return None


def save_rom_copy(buf, out, src_path):
    """Write buf (with fixed checksum) to out. Refuses the source ROM and the base ROM."""
    if os.path.abspath(out) in (os.path.abspath(src_path), os.path.abspath(DEFAULT_ROM)):
        raise ValueError("won't overwrite the source/base ROM; choose another file")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bak = backup_once(out)
    data = bytearray(buf)
    s = fix_checksum(data)
    with open(out, "wb") as f:
        f.write(data)
    return s, bak


def save_file_with_backup(buf, path):
    """Write an edited dump/raw map file back in place after making path.bak once. Refuses the base ROM."""
    if os.path.abspath(path) == os.path.abspath(DEFAULT_ROM):
        raise ValueError("won't overwrite the base ROM")
    bak = backup_once(path)
    with open(path, "wb") as f:
        f.write(buf)
    return bak


# ---------------------------------------------------------------- tilemap GUI
def run_tilemap_gui(rom_path, out_path, cfg):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    rom = bytearray(open(rom_path, "rb").read())
    files = {}
    TITLE = "SMB1 SNES tilemap editor"
    root = tk.Tk()
    root.title(TITLE)
    S = dict(tm=None, gfx=None, pal=None, hexpal=None, zoom=2, tzoom=2, grid=True, brush=0, undo=[], dirty=set(),
             out=out_path, img=None, timg=None, bimg=None, tpal=None)
    TW = 16  # tiles per row in the tileset view

    # --- source config bar
    cfgf = ttk.Frame(root); cfgf.pack(side="top", fill="x", padx=4, pady=4)
    V = {k: tk.StringVar() for k in ("map_kind", "map_path", "map_off", "size", "tiles_kind", "tiles_path", "tiles_off",
                                     "bpp", "pal_kind", "pal_path", "pal_off", "preset", "quick")}

    def set_cfg(c):
        defaults = dict(map_kind="ROM", map_off="3F5C00", size="32x32", tiles_kind="ROM", tiles_off="3F0000", bpp="8",
                        pal_kind="ROM", pal_off="3F6400", preset="Greyscale", map_path="", tiles_path="", pal_path="")
        for k, d in defaults.items():
            v = c.get(k, d)
            if k.endswith("_path") and not v:
                v = V[k].get()  # keep a previously chosen file when a quick preset doesn't name one
            V[k].set(str(v))

    def src_row(r, name, kinds, prefix):
        ttk.Label(cfgf, text=name).grid(row=r, column=0, sticky="w")
        ttk.Combobox(cfgf, textvariable=V[prefix + "_kind"], values=kinds, state="readonly", width=7).grid(row=r, column=1)
        ttk.Label(cfgf, text="offset").grid(row=r, column=2)
        ttk.Entry(cfgf, textvariable=V[prefix + "_off"], width=12).grid(row=r, column=3)

        def pick():
            p = filedialog.askopenfilename(title=f"{name} source file (VRAM/CGRAM dump, raw .bin)")
            if p:
                V[prefix + "_path"].set(p); V[prefix + "_kind"].set("File")
        ttk.Button(cfgf, text="File…", width=6, command=pick).grid(row=r, column=4)
        ttk.Label(cfgf, textvariable=V[prefix + "_path"], width=45, foreground="#555").grid(row=r, column=5, sticky="w")

    ttk.Label(cfgf, text="Quick load").grid(row=0, column=0, sticky="w")
    qcb = ttk.Combobox(cfgf, textvariable=V["quick"], values=list(KNOWN_MAPS), state="readonly", width=45)
    qcb.grid(row=0, column=1, columnspan=5, sticky="w")
    qcb.bind("<<ComboboxSelected>>", lambda e: (set_cfg(KNOWN_MAPS[V["quick"].get()]), load()))
    src_row(1, "Map", ["ROM", "File"], "map")
    src_row(2, "Tiles", ["ROM", "File"], "tiles")
    src_row(3, "Palette", ["ROM", "File", "Preset"], "pal")
    ttk.Label(cfgf, text="Size").grid(row=1, column=6)
    ttk.Combobox(cfgf, textvariable=V["size"], values=list(MAP_SIZES), state="readonly", width=6).grid(row=1, column=7)
    ttk.Label(cfgf, text="BPP").grid(row=2, column=6)
    ttk.Combobox(cfgf, textvariable=V["bpp"], values=["2", "4", "8"], state="readonly", width=6).grid(row=2, column=7)
    ttk.Label(cfgf, text="Preset").grid(row=3, column=6)
    pcb = ttk.Combobox(cfgf, textvariable=V["preset"], values=list(PRESETS), state="readonly", width=16)
    pcb.grid(row=3, column=7)
    pcb.bind("<<ComboboxSelected>>", lambda e: (V["pal_kind"].set("Preset"), load()))
    ttk.Button(cfgf, text="Load / refresh", command=lambda: load()).grid(row=1, column=8, rowspan=3, padx=6)

    # --- body: map | tileset | controls
    body = ttk.Frame(root); body.pack(side="top", fill="both", expand=True)
    mfr = ttk.Frame(body); mfr.pack(side="left", fill="both", expand=True, padx=4)
    mapc = tk.Canvas(mfr, width=640, height=540, bg="#202020", highlightthickness=0)
    mhs = ttk.Scrollbar(mfr, orient="horizontal", command=mapc.xview)
    mvs = ttk.Scrollbar(mfr, orient="vertical", command=mapc.yview)
    mapc.configure(xscrollcommand=mhs.set, yscrollcommand=mvs.set)
    mapc.grid(row=0, column=0, sticky="nsew"); mvs.grid(row=0, column=1, sticky="ns"); mhs.grid(row=1, column=0, sticky="ew")
    mfr.rowconfigure(0, weight=1); mfr.columnconfigure(0, weight=1)
    hover = ttk.Label(mfr, text="", width=95); hover.grid(row=2, column=0, columnspan=2, sticky="w")

    tfr = ttk.Frame(body); tfr.pack(side="left", fill="y", padx=4)
    ttk.Label(tfr, text="Tileset (click = brush tile)").pack(anchor="w")
    tsc = tk.Canvas(tfr, width=TW * 8 * S["tzoom"], height=540, bg="#202020", highlightthickness=0)
    tvs = ttk.Scrollbar(tfr, orient="vertical", command=tsc.yview)
    tsc.configure(yscrollcommand=tvs.set)
    tsc.pack(side="left", fill="y"); tvs.pack(side="left", fill="y")

    rt = ttk.Frame(body); rt.pack(side="left", fill="y", padx=4)
    ttk.Label(rt, text="Brush").pack(anchor="w")
    bprev = tk.Canvas(rt, width=64, height=64, bg="black", highlightthickness=1); bprev.pack(pady=2)
    binfo = ttk.Label(rt, text=""); binfo.pack(anchor="w")
    tilev, palv, priov, hv, vv = tk.StringVar(value="000"), tk.StringVar(value="0"), tk.IntVar(), tk.IntVar(), tk.IntVar()
    bf = ttk.Frame(rt); bf.pack(anchor="w", pady=2)
    ttk.Label(bf, text="Tile (hex)").grid(row=0, column=0, sticky="w")
    te = ttk.Entry(bf, textvariable=tilev, width=6); te.grid(row=0, column=1, sticky="w")
    ttk.Label(bf, text="Palette").grid(row=1, column=0, sticky="w")
    sp = tk.Spinbox(bf, from_=0, to=7, width=4, textvariable=palv); sp.grid(row=1, column=1, sticky="w")
    ttk.Checkbutton(bf, text="Priority", variable=priov, command=lambda: brush_from_controls()).grid(row=2, column=0, sticky="w")
    ttk.Checkbutton(bf, text="H flip", variable=hv, command=lambda: brush_from_controls()).grid(row=3, column=0, sticky="w")
    ttk.Checkbutton(bf, text="V flip", variable=vv, command=lambda: brush_from_controls()).grid(row=3, column=1, sticky="w")
    sp.configure(command=lambda: brush_from_controls())
    te.bind("<Return>", lambda e: brush_from_controls())
    sp.bind("<Return>", lambda e: brush_from_controls())

    zv, gv = tk.IntVar(value=S["zoom"]), tk.BooleanVar(value=True)
    of = ttk.Frame(rt); of.pack(anchor="w", pady=4)
    ttk.Label(of, text="Map zoom").grid(row=0, column=0)
    for n, zz in enumerate((1, 2, 3)):
        ttk.Radiobutton(of, text=f"{zz}x", variable=zv, value=zz,
                        command=lambda: (S.update(zoom=zv.get()), redraw_map())).grid(row=0, column=1 + n)
    ttk.Checkbutton(of, text="Cell grid", variable=gv, command=lambda: (S.update(grid=gv.get()), draw_map_grid())
                    ).grid(row=1, column=0, columnspan=3, sticky="w")
    status = ttk.Label(rt, text="", foreground="#555", wraplength=260); status.pack(anchor="w", pady=4)

    # --- drawing helpers
    def block_data(rows, z):
        hp = S["hexpal"]
        out = []
        for r in rows:
            line = "{" + " ".join(hp[c] for c in r for _ in range(z)) + "}"
            out.extend([line] * z)
        return " ".join(out)

    def redraw_map():
        mapc.delete("all")
        tm, z = S["tm"], S["zoom"]
        if tm is None:
            return
        W, H = tm.w * 8 * z, tm.h * 8 * z
        img = tk.PhotoImage(width=W, height=H)
        S["img"] = img
        for y in range(tm.h):
            rows = [[] for _ in range(8)]
            for x in range(tm.w):
                for dy, r in enumerate(cell_pixels(S["gfx"], tm.get(x, y))):
                    rows[dy].extend(r)
            img.put(block_data(rows, z), to=(0, y * 8 * z))
        mapc.create_image(0, 0, image=img, anchor="nw", tags="img")
        mapc.configure(scrollregion=(0, 0, W, H))
        draw_map_grid()

    def draw_map_cell(x, y):
        z = S["zoom"]
        S["img"].put(block_data(cell_pixels(S["gfx"], S["tm"].get(x, y)), z), to=(x * 8 * z, y * 8 * z))

    def draw_map_grid():
        """Thin cell grid (optional) and red lines on the 32x32 screen boundaries."""
        mapc.delete("grid")
        tm, z = S["tm"], S["zoom"]
        if tm is None:
            return
        c, W, H = 8 * z, tm.w * 8 * z, tm.h * 8 * z
        for x in range(tm.w + 1):
            if x % 32 == 0 or S["grid"]:
                mapc.create_line(x * c, 0, x * c, H, fill="#ff4040" if x % 32 == 0 else "#2a6a78", tags="grid")
        for y in range(tm.h + 1):
            if y % 32 == 0 or S["grid"]:
                mapc.create_line(0, y * c, W, y * c, fill="#ff4040" if y % 32 == 0 else "#2a6a78", tags="grid")
        mapc.tag_raise("hov")

    def redraw_tileset():
        tsc.delete("all")
        gfx, z = S["gfx"], S["tzoom"]
        if gfx is None:
            return
        pal = decode_entry(S["brush"])[1]
        n = gfx.count()
        nrows = (n + TW - 1) // TW
        S["tpal"] = pal
        if nrows:
            img = tk.PhotoImage(width=TW * 8 * z, height=nrows * 8 * z)
            S["timg"] = img
            for r in range(nrows):
                rows = [[0] * (TW * 8) for _ in range(8)]
                for c in range(TW):
                    i = r * TW + c
                    if i >= n:
                        break
                    for dy, line in enumerate(gfx.tile(i)):
                        rows[dy][c * 8:c * 8 + 8] = [gfx.colour_index(pal, v) for v in line]
                img.put(block_data(rows, z), to=(0, r * 8 * z))
            tsc.create_image(0, 0, image=img, anchor="nw")
        tsc.configure(scrollregion=(0, 0, TW * 8 * z, max(1, nrows) * 8 * z))
        mark_tile()

    def mark_tile():
        tsc.delete("sel")
        z, t = S["tzoom"], decode_entry(S["brush"])[0]
        x, y = (t % TW) * 8 * z, (t // TW) * 8 * z
        tsc.create_rectangle(x, y, x + 8 * z, y + 8 * z, outline="#ffff00", width=2, tags="sel")

    def update_brush():
        t, p, pr, h, v = decode_entry(S["brush"])
        tilev.set(f"{t:03X}"); palv.set(str(p)); priov.set(pr); hv.set(h); vv.set(v)
        binfo.config(text=f"tile {t} (0x{t:03X}) pal {p} prio {pr} H{h} V{v}\nword ${S['brush']:04X}")
        bprev.delete("all")
        if S["gfx"] is not None:
            img = tk.PhotoImage(width=64, height=64)
            img.put(block_data(cell_pixels(S["gfx"], S["brush"]), 8), to=(0, 0))
            S["bimg"] = img
            bprev.create_image(0, 0, image=img, anchor="nw")
            if S["tpal"] != p:
                redraw_tileset()
            else:
                mark_tile()

    def set_brush(word):
        S["brush"] = word
        update_brush()

    def brush_from_controls():
        try:
            word = encode_entry(int(tilev.get(), 16), int(palv.get()), priov.get(), hv.get(), vv.get())
        except (ValueError, tk.TclError) as e:
            status.config(text=f"Bad brush value: {e}")
            return
        set_brush(word)

    # --- map interaction
    def set_dirty():
        S["dirty"].add(S["tm"].key)
        root.title(TITLE + " *")

    def push_undo():
        S["undo"].append(S["tm"].snapshot())
        if len(S["undo"]) > 200:
            S["undo"].pop(0)

    def undo():
        if S["undo"] and S["tm"] is not None:
            S["tm"].restore(S["undo"].pop()); set_dirty(); redraw_map()

    def cell_at(ev):
        tm, z = S["tm"], S["zoom"]
        if tm is None:
            return None
        x, y = int(mapc.canvasx(ev.x)) // (8 * z), int(mapc.canvasy(ev.y)) // (8 * z)
        return (x, y) if 0 <= x < tm.w and 0 <= y < tm.h else None

    def map_hover(ev):
        mapc.delete("hov")
        c = cell_at(ev)
        if c is None:
            hover.config(text="")
            return
        (x, y), z, tm = c, S["zoom"], S["tm"]
        mapc.create_rectangle(x * 8 * z, y * 8 * z, (x + 1) * 8 * z, (y + 1) * 8 * z, outline="#ff00ff", width=2, tags="hov")
        w = tm.get(x, y)
        t, p, pr, h, v = decode_entry(w)
        a = tm.addr(x, y)
        where = f"ROM 0x{a:06X}" if tm.key == "ROM" else f"{os.path.basename(tm.key)} +0x{a:X}"
        hover.config(text=f"cell ({x},{y})  word ${w:04X}  tile {t} (0x{t:03X})  pal {p}  prio {pr}  H{h} V{v}  {where}")

    def map_paint(ev):
        c = cell_at(ev)
        if c is None or S["tm"].get(*c) == S["brush"]:
            return
        S["tm"].set(c[0], c[1], S["brush"])
        set_dirty(); draw_map_cell(*c); map_hover(ev)

    def map_press(ev):
        if S["tm"] is not None:
            push_undo()  # one undo step per stroke
            map_paint(ev)

    def map_pick(ev):
        c = cell_at(ev)
        if c is not None:
            set_brush(S["tm"].get(*c))
            status.config(text=f"Picked ${S['brush']:04X} from cell {c}")

    mapc.bind("<Button-1>", map_press)
    mapc.bind("<B1-Motion>", map_paint)
    mapc.bind("<Button-3>", map_pick)
    mapc.bind("<Motion>", map_hover)
    mapc.bind("<Leave>", lambda e: (mapc.delete("hov"), hover.config(text="")))
    mapc.bind("<MouseWheel>", lambda e: mapc.yview_scroll(-1 if e.delta > 0 else 1, "units"))
    mapc.bind("<Shift-MouseWheel>", lambda e: mapc.xview_scroll(-1 if e.delta > 0 else 1, "units"))

    def tile_click(ev):
        if S["gfx"] is None:
            return
        z = S["tzoom"]
        x, y = int(tsc.canvasx(ev.x)) // (8 * z), int(tsc.canvasy(ev.y)) // (8 * z)
        i = y * TW + x
        if 0 <= x < TW and 0 <= i < S["gfx"].count():
            t, p, pr, h, v = decode_entry(S["brush"])
            set_brush(encode_entry(i, p, pr, h, v))

    tsc.bind("<Button-1>", tile_click)
    tsc.bind("<MouseWheel>", lambda e: tsc.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    # --- load / save
    def current_cfg():
        return {k: v.get() for k, v in V.items()}

    def load():
        try:
            tm, gfx, pal = load_view(rom, current_cfg(), files)
        except (ValueError, OSError, KeyError) as e:
            messagebox.showerror("Load failed", str(e))
            return False
        S.update(tm=tm, gfx=gfx, pal=pal, hexpal=["#%02x%02x%02x" % c for c in pal], undo=[], tpal=None)
        redraw_map(); redraw_tileset(); update_brush()
        status.config(text=f"Loaded {tm.w}x{tm.h} map at {'ROM' if tm.key == 'ROM' else os.path.basename(tm.key)} "
                           f"0x{tm.off:X}; {gfx.count()} tiles @0x{gfx.off:X} {gfx.bpp}bpp.\n"
                           "Edits to other maps stay in memory until saved.")
        return True

    def save(as_new=False):
        if not S["dirty"]:
            status.config(text="Nothing to save.")
            return
        msgs = []
        for key in sorted(S["dirty"]):
            try:
                if key == "ROM":
                    out = S["out"]
                    if as_new or not out:
                        out = filedialog.asksaveasfilename(initialfile=os.path.basename(out or "hack_tilemap.sfc"),
                                                           initialdir=os.path.dirname(out or DEFAULT_MAP_OUT),
                                                           defaultextension=".sfc", filetypes=[("SNES ROM", "*.sfc")])
                        if not out:
                            continue
                    s, bak = save_rom_copy(rom, out, rom_path)
                    S["out"] = out
                    msgs.append(f"ROM -> {out} (checksum 0x{s:04X})" + (f", backup {os.path.basename(bak)}" if bak else ""))
                else:
                    bak = save_file_with_backup(files[key], key)
                    msgs.append(f"{key}" + (f" (backup {os.path.basename(bak)})" if bak else " (.bak already existed)"))
            except (ValueError, OSError) as e:
                messagebox.showerror("Save failed", f"{key}: {e}")
                continue
            S["dirty"].discard(key)
        if not S["dirty"]:
            root.title(TITLE)
        status.config(text="Saved: " + "; ".join(msgs) + "\nSource ROM untouched." if msgs else "Nothing saved.")

    def export_png():
        if S["tm"] is None:
            return
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile="tilemap.png", filetypes=[("PNG", "*.png")])
        if p:
            write_png(p, render_map(S["tm"], S["gfx"]), S["pal"])
            status.config(text=f"Exported {p}")

    bf3 = ttk.Frame(rt); bf3.pack(pady=6, anchor="w")
    ttk.Button(bf3, text="Undo", command=undo).grid(row=0, column=0)
    ttk.Button(bf3, text="Export PNG", command=export_png).grid(row=0, column=1)
    ttk.Button(bf3, text="Save (build/)", command=save).grid(row=1, column=0)
    ttk.Button(bf3, text="Save ROM as…", command=lambda: save(True)).grid(row=1, column=1)
    ttk.Label(rt, text="Map: left-click/drag paint brush,\nright-click pick entry into brush.\n"
                       "Wheel scroll, Shift+wheel horizontal.\nCtrl+Z undo · Ctrl+S save", foreground="#555").pack(anchor="w")
    root.bind("<Control-z>", lambda e: undo())
    root.bind("<Control-s>", lambda e: save())

    def on_close():
        if S["dirty"] and not messagebox.askyesno("Unsaved changes", "Discard unsaved map changes and quit?"):
            return
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)

    set_cfg(cfg)
    ok = load()
    if "--test" in sys.argv:
        # scripted smoke test: paint one cell with a flipped brush, check write-through, undo it
        assert ok, "load failed"
        tm = S["tm"]
        before = tm.snapshot()
        set_brush(encode_entry(1, 1, 1, 1, 0))
        push_undo(); tm.set(0, 0, S["brush"]); set_dirty(); draw_map_cell(0, 0)
        assert tm.get(0, 0) == S["brush"] and tm.buf[tm.off:tm.off + 2] == bytes([S["brush"] & 0xFF, S["brush"] >> 8])
        undo()
        assert tm.snapshot() == before
        root.update(); root.destroy(); print("tilemap gui ok"); return
    root.mainloop()


# ---------------------------------------------------------------- GUI
def run_gui(rom_path, out_path):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    base = open(rom_path, "rb").read()
    rom = bytearray(base)
    if not check_tiles(rom):
        print("warning: some tiles have data in bitplanes 2/3; those planes are preserved but not shown")
    root = tk.Tk()
    root.title("SMB1 SNES tile editor")
    S = {"sel": 0, "color": 1, "pal": [0x22, 0x16, 0x27, 0x18], "clip": None, "undo": [], "dirty": False,
         "out": out_path, "tool": "pencil"}
    CELL = 32
    S.update(zoom=3, grid=True, nums=False)
    SW = SHEET_W * 8
    SH = N_TILES // SHEET_W * 8

    def rgb_hex(nes):
        r, g, b = nes_rgb(rom, nes)
        return f"#{r:02x}{g:02x}{b:02x}"

    # --- widgets
    left = ttk.Frame(root); left.pack(side="left", fill="y", padx=4, pady=4)
    right = ttk.Frame(root); right.pack(side="left", fill="both", padx=4, pady=4)
    opts = ttk.Frame(left); opts.pack(side="top", fill="x")
    hover_lbl = ttk.Label(left, text="hover a tile", width=60); hover_lbl.pack(side="bottom", anchor="w")
    sheet = tk.Canvas(left, width=SW * S["zoom"], height=600, bg="#202020", highlightthickness=0)
    sb = ttk.Scrollbar(left, orient="vertical", command=sheet.yview)
    sheet.configure(yscrollcommand=sb.set, scrollregion=(0, 0, SW * S["zoom"], SH * S["zoom"]))
    sheet.pack(side="left"); sb.pack(side="left", fill="y")
    edit = tk.Canvas(right, width=8 * CELL, height=8 * CELL, bg="black", highlightthickness=1)
    edit.pack()
    info = ttk.Label(right, text=""); info.pack(anchor="w")
    swf = ttk.Frame(right); swf.pack(pady=4)
    status = ttk.Label(right, text="", foreground="#555", wraplength=300); status.pack(anchor="w", pady=2)
    prev = tk.Canvas(right, width=8 * 6, height=8 * 6, highlightthickness=1); prev.pack(pady=4)
    ttk.Label(right, text="Neighbours (selected tile outlined)").pack()
    NB = 5
    nbc = tk.Canvas(right, width=24 * NB, height=24 * NB, bg="#202020", highlightthickness=1); nbc.pack(pady=2)

    def tile_img(i, scale):
        """PhotoImage of tile i scaled with current palette."""
        px = decode_tile(rom, i)
        img = tk.PhotoImage(width=8 * scale, height=8 * scale)
        cols = [rgb_hex(n) for n in S["pal"]]
        for y in range(8):
            for x in range(8):
                img.put(cols[px[y][x]], to=(x * scale, y * scale, (x + 1) * scale, (y + 1) * scale))
        return img

    imgs = {}

    def redraw_tile_on_sheet(i):
        img = tile_img(i, S["zoom"])
        imgs[i] = img
        z = S["zoom"]
        x, y = (i % SHEET_W) * 8 * z, (i // SHEET_W) * 8 * z
        sheet.delete(f"t{i}")
        sheet.create_image(x, y, image=img, anchor="nw", tags=f"t{i}")
        sheet.tag_raise("ov"); sheet.tag_raise("sel"); sheet.tag_raise("hov")

    def redraw_sheet():
        sheet.delete("all")
        z = S["zoom"]
        sheet.configure(width=SW * z, scrollregion=(0, 0, SW * z, SH * z))
        for i in range(N_TILES):
            redraw_tile_on_sheet(i)
        draw_overlay()
        mark_sel()

    def draw_overlay():
        """Tile boundaries: thin line every 8px tile, brighter every 2 tiles (16x16 sprite cells),
        banner between sprite half (tiles 0-255) and background half."""
        sheet.delete("ov")
        z = S["zoom"]
        if S["grid"]:
            for c in range(SHEET_W + 1):
                sheet.create_line(c * 8 * z, 0, c * 8 * z, SH * z, fill="#00e0ff" if c % 2 == 0 else "#2a6a78", tags="ov")
            for r in range(N_TILES // SHEET_W + 1):
                col = "#ff4040" if r == 16 else ("#00e0ff" if r % 2 == 0 else "#2a6a78")
                sheet.create_line(0, r * 8 * z, SW * z, r * 8 * z, fill=col, width=2 if r == 16 else 1, tags="ov")
        if S["nums"]:
            for i in range(N_TILES):
                sheet.create_text((i % SHEET_W) * 8 * z + 2, (i // SHEET_W) * 8 * z + 1, text=f"{i:03X}", anchor="nw",
                                  fill="#ffffff", font=("Consolas", max(6, z + 3)), tags="ov")
        sheet.tag_raise("ov"); sheet.tag_raise("sel"); sheet.tag_raise("hov")

    def mark_sel():
        sheet.delete("sel")
        i = S["sel"]
        z = S["zoom"]
        x, y = (i % SHEET_W) * 8 * z, (i // SHEET_W) * 8 * z
        sheet.create_rectangle(x, y, x + 8 * z, y + 8 * z, outline="#ffff00", width=2, tags="sel")
        sheet.tag_raise("sel")
        draw_neighbours()

    def draw_neighbours():
        """Selected tile in the middle of a 3x3 block, plus flanking tiles, drawn 3px/pixel with grid lines."""
        nbc.delete("all")
        i0, k = S["sel"], 3
        cols = [rgb_hex(n) for n in S["pal"]]
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                cx, cy = i0 % SHEET_W + dx, i0 // SHEET_W + dy
                if not (0 <= cx < SHEET_W and 0 <= cy < N_TILES // SHEET_W):
                    continue
                px = decode_tile(rom, cy * SHEET_W + cx)
                ox, oy = (dx + 1) * 8 * k + 0, (dy + 1) * 8 * k + 0
                for y in range(8):
                    for x in range(8):
                        nbc.create_rectangle(ox + x * k, oy + y * k, ox + x * k + k, oy + y * k + k,
                                             fill=cols[px[y][x]], outline="")
        w = 8 * k
        for n in range(4):
            nbc.create_line(n * w, 0, n * w, 3 * w, fill="#00e0ff")
            nbc.create_line(0, n * w, 3 * w, n * w, fill="#00e0ff")
        nbc.create_rectangle(w, w, 2 * w, 2 * w, outline="#ffff00", width=2)

    def redraw_edit():
        edit.delete("all")
        px = decode_tile(rom, S["sel"])
        for y in range(8):
            for x in range(8):
                edit.create_rectangle(x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL,
                                      fill=rgb_hex(S["pal"][px[y][x]]), outline="#444")
        off = CHR_OFF + S["sel"] * TILE_BYTES
        info.config(text=f"tile {S['sel']} (0x{S['sel']:03X}) {'sprite' if S['sel'] < 256 else 'background'}  "
                         f"file 0x{off:06X}  SNES $F0:{off & 0xFFFF:04X}")
        prev.delete("all")
        for y in range(8):
            for x in range(8):
                prev.create_rectangle(x * 6, y * 6, x * 6 + 6, y * 6 + 6, fill=rgb_hex(S["pal"][px[y][x]]), outline="")
        redraw_tile_on_sheet(S["sel"])
        mark_sel()

    def snapshot():
        S["undo"].append((S["sel"], bytes(rom[CHR_OFF + S["sel"] * TILE_BYTES:CHR_OFF + (S["sel"] + 1) * TILE_BYTES])))
        if len(S["undo"]) > 500:
            S["undo"].pop(0)

    def set_dirty():
        S["dirty"] = True
        root.title("SMB1 SNES tile editor *")

    def paint(ev, color=None):
        x, y = ev.x // CELL, ev.y // CELL
        if not (0 <= x < 8 and 0 <= y < 8):
            return
        px = decode_tile(rom, S["sel"])
        c = S["color"] if color is None else color
        if px[y][x] == c:
            return
        px[y][x] = c
        encode_tile(rom, S["sel"], px)
        set_dirty(); redraw_edit()

    def press(ev):
        if S["tool"] == "pick":
            x, y = ev.x // CELL, ev.y // CELL
            if 0 <= x < 8 and 0 <= y < 8:
                S["color"] = decode_tile(rom, S["sel"])[y][x]; build_swatches()
            return
        snapshot()  # one undo step per stroke
        paint(ev)

    def press_erase(ev):
        snapshot()
        paint(ev, 0)

    edit.bind("<Button-1>", press)
    edit.bind("<B1-Motion>", paint)
    edit.bind("<Button-3>", press_erase)
    edit.bind("<B3-Motion>", lambda e: paint(e, 0))

    def pick_tile(ev):
        i = tile_at(ev)
        if i is not None:
            S["sel"] = i; redraw_edit()

    def tile_at(ev):
        z = S["zoom"]
        x, y = int(sheet.canvasx(ev.x)), int(sheet.canvasy(ev.y))
        if not (0 <= x < SW * z and 0 <= y < SH * z):
            return None
        return (y // (8 * z)) * SHEET_W + x // (8 * z)

    def hover(ev):
        i = tile_at(ev)
        sheet.delete("hov")
        if i is None:
            hover_lbl.config(text="")
            return
        z = S["zoom"]
        col, row = i % SHEET_W, i // SHEET_W
        x, y = col * 8 * z, row * 8 * z
        sheet.create_rectangle(x, y, x + 8 * z, y + 8 * z, outline="#ff00ff", width=2, tags="hov")
        off = CHR_OFF + i * TILE_BYTES
        hover_lbl.config(text=f"tile {i} (0x{i:03X})  col {col} row {row}  px x {col * 8}-{col * 8 + 7}, y {row * 8}-{row * 8 + 7}  "
                              f"ROM 0x{off:06X}-0x{off + TILE_BYTES - 1:06X}")
    sheet.bind("<Motion>", hover)
    sheet.bind("<Leave>", lambda e: (sheet.delete("hov"), hover_lbl.config(text="")))
    sheet.bind("<Button-1>", pick_tile)
    sheet.bind("<MouseWheel>", lambda e: sheet.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    # --- sheet view options
    gv = tk.BooleanVar(value=True); nv = tk.BooleanVar(value=False); zv = tk.IntVar(value=S["zoom"])

    def opt_changed():
        S.update(grid=gv.get(), nums=nv.get())
        draw_overlay()

    def zoom_changed(*_):
        S["zoom"] = zv.get(); redraw_sheet()
    ttk.Checkbutton(opts, text="Grid", variable=gv, command=opt_changed).pack(side="left")
    ttk.Checkbutton(opts, text="Tile numbers", variable=nv, command=opt_changed).pack(side="left")
    ttk.Label(opts, text="  Zoom").pack(side="left")
    for zz in (2, 3, 4, 5):
        ttk.Radiobutton(opts, text=f"{zz}x", variable=zv, value=zz, command=zoom_changed).pack(side="left")
    ttk.Label(opts, text="  bright = 16px sprite cell, red = sprite/BG split", foreground="#555").pack(side="left")

    # --- tile ops
    def getb(): return bytes(rom[CHR_OFF + S["sel"] * TILE_BYTES:CHR_OFF + (S["sel"] + 1) * TILE_BYTES])

    def transform(fn):
        snapshot()
        encode_tile(rom, S["sel"], fn(decode_tile(rom, S["sel"])))
        set_dirty(); redraw_edit()

    ops = {
        "Flip H": lambda p: [r[::-1] for r in p],
        "Flip V": lambda p: p[::-1],
        "Rotate": lambda p: [list(r) for r in zip(*p[::-1])],
        "Shift ←": lambda p: [r[1:] + r[:1] for r in p],
        "Shift →": lambda p: [r[-1:] + r[:-1] for r in p],
        "Shift ↑": lambda p: p[1:] + p[:1],
        "Shift ↓": lambda p: p[-1:] + p[:-1],
        "Clear": lambda p: [[0] * 8 for _ in range(8)],
    }
    bf = ttk.Frame(right); bf.pack(pady=2)
    for n, (name, fn) in enumerate(ops.items()):
        ttk.Button(bf, text=name, width=8, command=lambda f=fn: transform(f)).grid(row=n // 4, column=n % 4)

    def copy_t(): S["clip"] = decode_tile(rom, S["sel"]); status.config(text="Copied tile")

    def paste_t():
        if S["clip"]:
            transform(lambda p: [r[:] for r in S["clip"]])

    def undo():
        if S["undo"]:
            i, b = S["undo"].pop()
            rom[CHR_OFF + i * TILE_BYTES:CHR_OFF + (i + 1) * TILE_BYTES] = b
            S["sel"] = i; redraw_edit()
    bf2 = ttk.Frame(right); bf2.pack(pady=2)
    ttk.Button(bf2, text="Copy", width=8, command=copy_t).grid(row=0, column=0)
    ttk.Button(bf2, text="Paste", width=8, command=paste_t).grid(row=0, column=1)
    ttk.Button(bf2, text="Undo", width=8, command=undo).grid(row=0, column=2)
    ttk.Button(bf2, text="Pick tool", width=8, command=lambda: S.update(tool="pick" if S["tool"] == "pencil" else "pencil") or status.config(text=f"Tool: {S['tool']}")).grid(row=0, column=3)

    # --- palette preview
    def build_swatches():
        for w in swf.winfo_children():
            w.destroy()
        for k in range(4):
            b = tk.Button(swf, bg=rgb_hex(S["pal"][k]), width=4, height=2, relief="sunken" if k == S["color"] else "raised",
                          command=lambda k=k: (S.update(color=k), build_swatches()))
            b.grid(row=0, column=k, padx=2)
            ttk.Button(swf, text="…", width=3, command=lambda k=k: choose_nes(k)).grid(row=1, column=k)

    def choose_nes(k):
        top = tk.Toplevel(root); top.title(f"NES colour for slot {k} (preview only)")
        for n in range(64):
            tk.Button(top, bg=rgb_hex(n), width=3, height=1, text=f"{n:02X}", fg="#888",
                      command=lambda n=n: (S["pal"].__setitem__(k, n), top.destroy(), build_swatches(), redraw_sheet(), redraw_edit())
                      ).grid(row=n // 16, column=n % 16)

    pv = tk.StringVar(value="Mario (sprite)")
    cb = ttk.Combobox(right, textvariable=pv, values=list(PRESETS), state="readonly", width=22); cb.pack()
    cb.bind("<<ComboboxSelected>>", lambda e: (S.update(pal=list(PRESETS[pv.get()])), build_swatches(), redraw_sheet(), redraw_edit()))

    # --- file ops
    def save_rom(as_new=False):
        out = S["out"]
        if as_new or not out:
            out = filedialog.asksaveasfilename(initialfile=os.path.basename(out), initialdir=os.path.dirname(out) or ".",
                                               defaultextension=".sfc", filetypes=[("SNES ROM", "*.sfc")])
            if not out:
                return
        if os.path.abspath(out) == os.path.abspath(rom_path):
            messagebox.showerror("Refused", "Won't overwrite the source ROM. Choose another file.")
            return
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        data = bytearray(rom)
        s = fix_checksum(data)
        open(out, "wb").write(data)
        S["out"] = out; S["dirty"] = False; root.title("SMB1 SNES tile editor")
        status.config(text=f"Saved {out}\nchecksum 0x{s:04X}. Source ROM untouched.")

    def do_export():
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile="tiles.png", filetypes=[("PNG", "*.png")])
        if p:
            write_png(p, sheet_pixels(rom), [nes_rgb(rom, n) for n in S["pal"]])
            status.config(text=f"Exported {p} (128x256, 4-colour indexed, 16 tiles wide).")

    def do_import():
        p = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
        if not p:
            return
        try:
            png_to_rom(rom, p)
        except Exception as e:
            messagebox.showerror("Import failed", str(e)); return
        S["undo"].clear(); set_dirty(); redraw_sheet(); redraw_edit()
        status.config(text=f"Imported {p}. (Undo history cleared.)")

    bf3 = ttk.Frame(right); bf3.pack(pady=6)
    ttk.Button(bf3, text="Save ROM (build/)", command=save_rom).grid(row=0, column=0)
    ttk.Button(bf3, text="Save as…", command=lambda: save_rom(True)).grid(row=0, column=1)
    ttk.Button(bf3, text="Export PNG", command=do_export).grid(row=1, column=0)
    ttk.Button(bf3, text="Import PNG", command=do_import).grid(row=1, column=1)
    ttk.Label(right, text="Left-click paint · right-click erase (colour 0)\nCtrl+Z undo · Ctrl+S save", foreground="#555").pack()
    root.bind("<Control-z>", lambda e: undo())
    root.bind("<Control-s>", lambda e: save_rom())

    def on_close():
        if S["dirty"] and not messagebox.askyesno("Unsaved changes", "Discard unsaved changes and quit?"):
            return
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)

    build_swatches(); redraw_sheet(); redraw_edit()
    if "--test" in sys.argv:
        root.update(); root.destroy(); print("gui ok"); return
    root.mainloop()


# ---------------------------------------------------------------- selftest / CLI
def selftest():
    import tempfile
    rom = bytearray(open(DEFAULT_ROM, "rb").read())
    orig = bytes(rom)
    assert check_tiles(rom), "planes 2/3 not zero"
    # codec roundtrip
    for i in range(N_TILES):
        encode_tile(rom, i, decode_tile(rom, i))
    assert bytes(rom) == orig, "codec roundtrip changed bytes"
    # png roundtrip
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "s.png")
        write_png(p, sheet_pixels(rom), [nes_rgb(rom, n) for n in PRESETS["Mario (sprite)"]])
        r2 = bytearray(rom)
        png_to_rom(r2, p)
        assert bytes(r2) == orig, "png roundtrip changed bytes"
        # edit via png: flip a pixel
        rows = sheet_pixels(rom); rows[0][0] ^= 3
        write_png(p, rows, [(0, 0, 0)] * 4); png_to_rom(r2, p)
        assert r2[CHR_OFF] != orig[CHR_OFF] and sum(a != b for a, b in zip(r2, orig)) <= 2
    # checksum: unmodified ROM must keep its original header values
    c = bytearray(orig)
    s = fix_checksum(c)
    assert s == 0x6450 and bytes(c) == orig, f"checksum mismatch 0x{s:04X}"
    c[CHR_OFF] ^= 0xFF
    s2 = fix_checksum(c)
    assert s2 != 0x6450 and (c[HDR_CHK] | c[HDR_CHK + 1] << 8) ^ s2 == 0xFFFF
    print("selftest ok: codec, png roundtrip, checksum")
    tilemap_selftest(orig)


def tilemap_selftest(orig):
    import hashlib
    import tempfile
    base_hash = hashlib.sha1(open(DEFAULT_ROM, "rb").read()).hexdigest()
    # entry codec: all 65536 words round-trip, fields land in the right bits
    for w in range(0x10000):
        assert encode_entry(*decode_entry(w)) == w, f"entry roundtrip ${w:04X}"
    assert encode_entry(0x3FF, 7, 1, 1, 1) == 0xFFFF and encode_entry(5, 2, 0, 1, 0) == 0x4805
    assert decode_entry(0x8C12) == (0x012, 3, 0, 0, 1)
    for bad in ((1024,), (0, 8), (0, 0, 2)):
        try:
            encode_entry(*bad)
            raise AssertionError(f"encode_entry{bad} should fail")
        except ValueError:
            pass
    # screen layout of 64-wide / 64-tall maps
    assert map_index(31, 0, 32) == 31 and map_index(0, 1, 32) == 32
    assert map_index(32, 0, 64) == 1024 and map_index(0, 1, 64) == 32 and map_index(63, 31, 64) == 2047
    assert map_index(0, 32, 32) == 1024 and map_index(0, 32, 64) == 2048 and map_index(33, 33, 64) == 3072 + 32 + 1
    # write-through on a 64x64 map in a scratch buffer
    buf = bytearray(0x2000)
    tm = Tilemap(buf, 0, 64, 64, key="scratch")
    tm.set(33, 33, 0xC123)
    a = 2 * (3072 + 33)
    assert buf[a:a + 2] == b"\x23\xC1" and sum(1 for b in buf if b) == 2 and tm.get(33, 33) == 0xC123
    try:
        Tilemap(buf, 2, 64, 64)
        raise AssertionError("out-of-range map accepted")
    except ValueError:
        pass
    # generic planar decoder agrees with the game-CHR decoder (planes 2/3 zero there)
    rom = bytearray(orig)
    for i in range(N_TILES):
        assert decode_tile_bpp(rom, CHR_OFF + i * TILE_BYTES, 4) == decode_tile(rom, i), f"4bpp decode tile {i}"
    # flips
    g = TileGfx(rom, 0x302000, 4)
    t = next(i for i in range(256) if g.tile(i) != [r[::-1] for r in g.tile(i)])  # an asymmetric BG tile
    plain = cell_pixels(g, encode_entry(t, 1))
    assert cell_pixels(g, encode_entry(t, 1, h=1)) == [r[::-1] for r in plain]
    assert cell_pixels(g, encode_entry(t, 1, v=1)) == plain[::-1]
    assert all(c == 0 or 16 <= c < 20 for r in plain for c in r), "palette 1 of a 4-colour tile -> CGRAM 16-19"
    # parse_offset: hex file offsets and HiROM CPU addresses via snes2pc
    assert parse_offset("3F5C00") == parse_offset("0x3F5C00") == parse_offset("$FF:5C00") == 0x3F5C00
    # render the confirmed intro screen (8bpp, 32x32) and round-trip it through PNG
    files = {}
    tm, gfx, pal = load_view(rom, KNOWN_MAPS["Intro SUPER NINTENDO/MSU1 (confirmed)"], files)
    rows = render_map(tm, gfx)
    tiles_used = {decode_entry(tm.get(x, y))[0] for y in range(32) for x in range(32)}
    assert len(rows) == 256 and len(rows[0]) == 256 and len({c for r in rows for c in r}) > 2, "intro render looks empty"
    print(f"intro map: {len(tiles_used)} distinct tiles, max index {max(tiles_used)} (tile data holds {gfx.count()})")
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "intro.png")
        write_png(p, rows, pal)
        assert read_png_indexed(p) == rows, "map PNG roundtrip"
        # edit + save to a copy; source refused; second save makes .bak; base ROM unchanged
        word = encode_entry(5, 2, 1, 0, 1)
        tm.set(3, 4, word)
        out = os.path.join(td, "out.sfc")
        s, bak = save_rom_copy(rom, out, DEFAULT_ROM)
        assert bak is None
        s2, bak2 = save_rom_copy(rom, out, DEFAULT_ROM)
        assert bak2 == out + ".bak" and os.path.exists(bak2)
        for bad_out in (DEFAULT_ROM,):
            try:
                save_rom_copy(rom, bad_out, os.path.join(td, "other.sfc"))
                raise AssertionError("base ROM overwrite allowed")
            except ValueError:
                pass
        o = bytearray(open(out, "rb").read())
        a = tm.addr(3, 4)
        assert o[a] | o[a + 1] << 8 == word
        chk = bytes(o)
        assert fix_checksum(o) == s and bytes(o) == chk, "saved checksum invalid"
        diff = [i for i in range(len(o)) if o[i] != orig[i]]
        assert all(i in (a, a + 1) or HDR_CHK <= i < HDR_CHK + 4 for i in diff), "unexpected bytes changed"
        # file source (fake VRAM dump): edit writes back after .bak
        dump = os.path.join(td, "vram.bin")
        vram = bytearray(0x10000)
        vram[0:0x4000] = orig[0x300000:0x304000]  # same layout as the game: CHR -> VRAM word $0000, BG tiles at byte 0x2000
        open(dump, "wb").write(vram)
        c = dict(KNOWN_MAPS["In-game BG1 from a VRAM dump (choose file)"], map_path=dump, tiles_path=dump)
        tm2, gfx2, _ = load_view(rom, c, files)
        assert tm2.buf is gfx2.buf and tm2.key == os.path.abspath(dump) and (tm2.w, tm2.h) == (64, 32)
        tm2.set(40, 3, 0x0024)
        assert save_file_with_backup(tm2.buf, tm2.key) == os.path.abspath(dump) + ".bak"
        d = open(dump, "rb").read()
        assert d[0x5000 + 2 * map_index(40, 3, 64)] == 0x24 and open(dump + ".bak", "rb").read() == bytes(vram)
    assert hashlib.sha1(open(DEFAULT_ROM, "rb").read()).hexdigest() == base_hash, "base ROM changed!"
    print("tilemap selftest ok: entry codec, screen layout, 2/4/8bpp decode, flips, render+PNG, save/backup")


def map_cli(a):
    """Parse tilemap/maprender options -> (args, cfg)."""
    import argparse
    ap = argparse.ArgumentParser(prog="tile_editor.py tilemap|maprender", description="SNES tilemap viewer/editor")
    ap.add_argument("png", nargs="?", help="output PNG (maprender only)")
    ap.add_argument("--rom", default=DEFAULT_ROM)
    ap.add_argument("--out", default=DEFAULT_MAP_OUT)
    ap.add_argument("--map"); ap.add_argument("--map-file")
    ap.add_argument("--size", default="32x32", choices=list(MAP_SIZES))
    ap.add_argument("--tiles"); ap.add_argument("--tiles-file")
    ap.add_argument("--bpp", default=8, type=int, choices=[2, 4, 8])
    ap.add_argument("--pal"); ap.add_argument("--pal-file")
    ap.add_argument("--preset", choices=list(PRESETS))
    ap.add_argument("--test", action="store_true", help="GUI smoke test, then exit")
    o = ap.parse_args(a)
    cfg = dict(map_kind="File" if o.map_file else "ROM", map_path=o.map_file or "",
               map_off=o.map or ("0" if o.map_file else "3F5C00"), size=o.size,
               tiles_kind="File" if o.tiles_file else "ROM", tiles_path=o.tiles_file or "",
               tiles_off=o.tiles or ("0" if o.tiles_file else "3F0000"), bpp=o.bpp,
               pal_kind="Preset" if o.preset else ("File" if o.pal_file else "ROM"), pal_path=o.pal_file or "",
               pal_off=o.pal or ("0" if o.pal_file else "3F6400"), preset=o.preset or "Greyscale")
    return o, cfg


def main(a):
    cmd = a[0] if a else "gui"
    if cmd == "gui":
        pos = [x for x in a[1:] if not x.startswith("--")]
        run_gui(pos[0] if pos else DEFAULT_ROM, pos[1] if len(pos) > 1 else DEFAULT_OUT)
    elif cmd == "selftest":
        selftest()
    elif cmd == "tilemap":
        o, cfg = map_cli(a[1:])
        run_tilemap_gui(o.rom, o.out, cfg)
    elif cmd == "maprender":
        o, cfg = map_cli(a[1:])
        if not o.png:
            sys.exit("maprender needs an output PNG path")
        rom = bytearray(open(o.rom, "rb").read())
        tm, gfx, pal = load_view(rom, cfg, {})
        write_png(o.png, render_map(tm, gfx), pal)
        print(f"wrote {o.png} ({tm.w * 8}x{tm.h * 8}; map 0x{tm.off:X}, tiles 0x{gfx.off:X} {gfx.bpp}bpp)")
    elif cmd == "export" and len(a) >= 2:
        rom = open(a[2] if len(a) > 2 else DEFAULT_ROM, "rb").read()
        write_png(a[1], sheet_pixels(rom), [nes_rgb(rom, n) for n in PRESETS["Mario (sprite)"]])
        print("wrote", a[1])
    elif cmd == "import" and len(a) >= 3:
        src = a[3] if len(a) > 3 else DEFAULT_ROM
        if os.path.abspath(a[2]) == os.path.abspath(src):
            sys.exit("refusing to overwrite the source ROM")
        rom = bytearray(open(src, "rb").read())
        png_to_rom(rom, a[1])
        s = fix_checksum(rom)
        os.makedirs(os.path.dirname(os.path.abspath(a[2])), exist_ok=True)
        open(a[2], "wb").write(rom)
        print(f"wrote {a[2]} (checksum 0x{s:04X})")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
