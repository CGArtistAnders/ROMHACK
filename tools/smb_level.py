"""SMB1 level-data model for the infidelity NES->SNES port (no GUI).

NES address A in $8000-$FFFF lives at file offset 0x210000 + A (bank $A1).
Format and renderer logic follow doppelganger's SMBDIS (AreaParserCore / DecodeAreaData).
"""
import struct

PRG = 0x210000
def n2f(a): return PRG + a

# ---- table locations (NES addresses) -------------------------------------
T_WORLD_OFS   = 0x9CB4   # 8 bytes
T_AREA_ADDR   = 0x9CBC   # 36 bytes
T_AREADATA_H  = 0x9D28   # 4 bytes
T_AREADATA_LO = 0x9D2C   # 34 bytes
T_AREADATA_HI = 0x9D4E   # 34 bytes
T_BSCENE_DATA = 0x92FA   # 144
T_BSCENE_MT   = 0x938A   # 36
T_FSCENE_DATA = 0x93B1   # 39
T_TERRAIN_BITS= 0x93DC   # 32
T_BRICKQ      = 0xBDE8   # 14
T_MT_P0       = 0x8B10   # metatile tile tables; counts 39,46,10,6 (x4 bytes)
MT_COUNTS     = (39, 46, 10, 6)
T_PALETTES    = 0x8CA4   # water, ground, underground, castle (36 bytes each)
T_SNOW_DAY    = 0x8D34   # DaySnowPaletteData   ($3F00 x4: replaces BG palette 0)
T_SNOW_NIGHT  = 0x8D3C   # NightSnowPaletteData ($3F00 x4)
T_BG_COLORS   = 0x85CF   # BackgroundColors: 4 by area type, then 4 by bg-colour ctrl 4-7
T_NES_MASTER  = 0x208A14 # file offset: 64 BGR15 words
T_BG_CHR      = 0x302000 # file offset: NES BG pattern table as SNES 4bpp

AREA_TYPES = ["Water", "Ground", "Underground", "Castle"]
AREA_COUNTS = (3, 22, 3, 6)   # per type, in AreaDataAddr order

TERRAIN_NAMES = [
    "0 none", "1 floor 2", "2 ceiling 1, floor 2", "3 ceiling 3, floor 2",
    "4 ceiling 4, floor 2", "5 ceiling 8, floor 2", "6 ceiling 1, floor 5",
    "7 ceiling 3, floor 5", "8 ceiling 4, floor 5", "9 ceiling 1, floor 6",
    "A ceiling 1, no floor", "B ceiling 4, floor 6", "C ceiling 1, floor 9",
    "D ceiling 1, mid 5, floor 2", "E ceiling 1, mid 4, floor 2", "F solid"]
BGSCENE_NAMES = ["0 none", "1 clouds", "2 mountains + bushes", "3 trees + fences"]
STYLE_NAMES = ["0 tree ledges", "1 mushroom ledges", "2 bullet bill cannons", "3 cloud level"]
FG_NAMES = ["0 none", "1 water", "2 castle wall", "3 over water",
            "4 bg colour 4", "5 bg colour: day", "6 bg colour: night", "7 bg colour: castle"]
TIME_NAMES = ["0 none", "1 400", "2 300", "3 200"]
# BackSceneryMetatiles groups (BackSceneryData byte = row << 4 | group; 0 = nothing in that column)
BSCENE_ITEMS = ["0 (nothing)", "1 cloud left", "2 cloud middle", "3 cloud right", "4 bush left",
                "5 bush middle", "6 bush right", "7 mountain left", "8 mountain middle",
                "9 mountain right", "10 fence", "11 tall tree", "12 short tree",
                "13 (invalid)", "14 (invalid)", "15 (invalid)"]
BSCENE_COLS = 48          # each background type is a 3-page (48 column) repeating pattern

# ---- object kinds ----------------------------------------------------------
# key -> (label, family, code, rowKind, paramLabel, paramMax)
# rowKind: 'row' (0-11 chosen), 'fixed' (row implied by family)
K = {}
def _k(key, label, fam, code, hasrow, plabel, pmax):
    K[key] = (label, fam, code, hasrow, plabel, pmax)
_k('ledge',  'Ledge / cannon (per area style)', 'L', 1, True, 'length', 15)
_k('rbrick', 'Row of bricks',        'L', 2, True, 'length', 15)
_k('rsolid', 'Row of solid blocks',  'L', 3, True, 'length', 15)
_k('rcoin',  'Row of coins',         'L', 4, True, 'length', 15)
_k('cbrick', 'Column of bricks',     'L', 5, True, 'height-1', 15)
_k('csolid', 'Column of solid blocks','L', 6, True, 'height-1', 15)
_k('pipe',   'Pipe (enterable)',     'P', 1, True, 'height-1', 7)
_k('dpipe',  'Pipe (decoration)',    'P', 0, True, 'height-1', 7)
_k('q_power','? block: power-up',    'S', 0, True, '', 0)
_k('q_coin', '? block: coin',        'S', 1, True, '', 0)
_k('h_coin', 'Hidden block: coin',   'S', 2, True, '', 0)
_k('h_1up',  'Hidden block: 1-up',   'S', 3, True, '', 0)
_k('b_power','Brick: power-up',      'S', 4, True, '', 0)
_k('b_vine', 'Brick: vine',          'S', 5, True, '', 0)
_k('b_star', 'Brick: star',          'S', 6, True, '', 0)
_k('b_coins','Brick: 10 coins',      'S', 7, True, '', 0)
_k('b_1up',  'Brick: 1-up',          'S', 8, True, '', 0)
_k('wpipe',  'Water pipe (decor)',   'S', 9, True, '', 0)
_k('empty',  'Empty (hit) block',    'S', 10, True, '', 0)
_k('spring', 'Jumpspring',           'S', 11, True, '', 0)
_k('hole',   'Hole / pit',           'C', 0, False, 'length', 15)
_k('pulley', 'Pulley rope',          'C', 1, False, 'length', 15)
_k('bridge_h','Bridge (high)',       'C', 2, False, 'length', 15)
_k('bridge_m','Bridge (middle)',     'C', 3, False, 'length', 15)
_k('bridge_l','Bridge (low)',        'C', 4, False, 'length', 15)
_k('hole_w', 'Water pit',            'C', 5, False, 'length', 15)
_k('qrow_h', '? block row (high)',   'C', 6, False, 'length', 15)
_k('qrow_l', '? block row (low)',    'C', 7, False, 'length', 15)
_k('rope',   'Endless rope',         'F', 0, False, '', 0)
_k('balrope','Balance platform rope','F', 1, False, 'rope length', 15)
_k('castle', 'Castle',               'F', 2, False, 'start row', 15)
_k('stairs', 'Staircase',            'F', 3, False, 'length', 8)
_k('exitpipe','Sideways exit pipe',  'F', 4, False, 'height', 15)
_k('flagball','Flag balls',          'F', 5, False, 'length', 15)
_k('intropipe','Intro pipe',         'D', 0, False, '', 0)
_k('flagpole','Flagpole',            'D', 1, False, '', 0)
_k('axe',    'Axe',                  'D', 2, False, '', 0)
_k('chain',  'Chain',                'D', 3, False, '', 0)
_k('cbridge','Castle bridge',        'D', 4, False, '', 0)
_k('lock_w', 'Scroll lock (warp zone)','D', 5, False, '', 0)
_k('lock',   'Scroll lock',          'D', 6, False, '', 0)
_k('lock2',  'Scroll lock (alt)',    'D', 7, False, '', 0)
_k('frenzy_f','Frenzy: flying cheeps','D', 8, False, '', 0)
_k('frenzy_b','Frenzy: bullets/cheeps','D', 9, False, '', 0)
_k('frenzy_s','Frenzy: stop',        'D', 10, False, '', 0)
_k('loop',   'Loop command',         'D', 11, False, '', 0)
_k('alter',  'Change terrain + background', 'A', 0, False, 'terrain', 15)
_k('alter_fg','Change foreground / bg colour','B', 0, False, 'value 0-7', 7)
_k('raw',    'Unknown (raw bytes)',  'X', 0, False, '', 0)

FAM_LOOKUP = {}
for _key, _v in K.items():
    FAM_LOOKUP[(_v[1], _v[2])] = _key


class Obj:
    __slots__ = ('x', 'kind', 'row', 'param', 'param2', 'raw')
    def __init__(self, x, kind, row=0, param=0, param2=0, raw=None):
        self.x, self.kind, self.row, self.param, self.param2, self.raw = x, kind, row, param, param2, raw
    def copy(self): return Obj(self.x, self.kind, self.row, self.param, self.param2, self.raw)
    def label(self): return K[self.kind][0]
    def uses_row(self): return K[self.kind][3]


class Area:
    def __init__(self):
        self.header = [0, 0]
        self.objs = []
    @property
    def time(self): return self.header[0] >> 6
    @property
    def entrance(self): return (self.header[0] >> 3) & 7
    @property
    def fg(self): return self.header[0] & 7
    @property
    def style(self): return self.header[1] >> 6
    @property
    def bgscene(self): return (self.header[1] >> 4) & 3
    @property
    def terrain(self): return self.header[1] & 15
    def set_header(self, time=None, entrance=None, fg=None, style=None, bgscene=None, terrain=None):
        time = self.time if time is None else time
        entrance = self.entrance if entrance is None else entrance
        fg = self.fg if fg is None else fg
        style = self.style if style is None else style
        bgscene = self.bgscene if bgscene is None else bgscene
        terrain = self.terrain if terrain is None else terrain
        self.header = [(time << 6) | (entrance << 3) | fg, (style << 6) | (bgscene << 4) | terrain]
    def copy(self):
        a = Area(); a.header = list(self.header); a.objs = [o.copy() for o in self.objs]; return a
    def key(self):
        """Value identity (header + objects) - used to detect 'unchanged' areas."""
        return (tuple(self.header), tuple((o.x, o.kind, o.row, o.param, o.param2, o.raw) for o in self.objs))


def decode_objects(data):
    """data: bytes of area data after the 2 header bytes, up to $FD. Returns Obj list."""
    objs = []; page = 0; i = 0
    while i + 1 < len(data) and data[i] != 0xFD:
        b0, b1 = data[i], data[i + 1]; i += 2
        y = b0 & 15; xc = b0 >> 4; hi = b1 & 0x70; lo = b1 & 15
        if y == 13 and not (b1 & 0x40):       # page control
            page = b1 & 0x1F
            continue
        if b1 & 0x80: page += 1
        x = page * 16 + xc
        if y == 13:
            code = b1 & 0x3F
            key = FAM_LOOKUP.get(('D', code))
            objs.append(Obj(x, key, 13) if key else Obj(x, 'raw', raw=(b0 & 0x0F, b1 & 0x7F)))
        elif y == 14:
            if b1 & 0x40: objs.append(Obj(x, 'alter_fg', 14, b1 & 7, (b1 >> 3) & 7))  # param2 = unused bits, kept
            else: objs.append(Obj(x, 'alter', 14, lo, (b1 >> 4) & 3))
        elif y == 12 or y == 15:
            fam = 'C' if y == 12 else 'F'
            key = FAM_LOOKUP.get((fam, (b1 >> 4) & 7))
            objs.append(Obj(x, key, y, lo) if key else Obj(x, 'raw', raw=(b0 & 0x0F, b1 & 0x7F)))
        elif hi == 0:
            key = FAM_LOOKUP.get(('S', lo))
            objs.append(Obj(x, key, y) if key else Obj(x, 'raw', raw=(b0 & 0x0F, b1 & 0x7F)))
        elif hi == 0x70:
            objs.append(Obj(x, 'pipe' if b1 & 8 else 'dpipe', y, lo & 7))
        else:
            objs.append(Obj(x, FAM_LOOKUP[('L', hi >> 4)], y, lo))
    return objs


def encode_objects(objs):
    out = bytearray(); page = 0
    for o in sorted(objs, key=lambda o: o.x):   # stable: parser needs ascending columns
        p, xc = divmod(o.x, 16); flag = 0
        if p == page + 1: flag = 0x80
        elif p != page:
            out += bytes([0x0D, p & 0x1F])
        page = p
        label, fam, code, hasrow, _, _ = K[o.kind]
        if fam == 'X':
            b0 = (xc << 4) | o.raw[0]; b1 = o.raw[1]
        elif fam == 'L': b0 = (xc << 4) | o.row; b1 = (code << 4) | o.param
        elif fam == 'P': b0 = (xc << 4) | o.row; b1 = 0x70 | (8 if code else 0) | (o.param & 7)
        elif fam == 'S': b0 = (xc << 4) | o.row; b1 = code
        elif fam == 'C': b0 = (xc << 4) | 12; b1 = (code << 4) | o.param
        elif fam == 'F': b0 = (xc << 4) | 15; b1 = (code << 4) | o.param
        elif fam == 'D': b0 = (xc << 4) | 13; b1 = 0x40 | code
        elif fam == 'A': b0 = (xc << 4) | 14; b1 = (o.param2 << 4) | o.param
        elif fam == 'B': b0 = (xc << 4) | 14; b1 = 0x40 | ((o.param2 & 7) << 3) | (o.param & 7)
        out += bytes([b0, b1 | flag])
    out.append(0xFD)
    return bytes(out)


class Rom:
    def __init__(self, path):
        self.path = path
        self.data = bytearray(open(path, 'rb').read())
        d = self.data
        self.world_ofs = list(d[n2f(T_WORLD_OFS):n2f(T_WORLD_OFS) + 8])
        self.area_addr = list(d[n2f(T_AREA_ADDR):n2f(T_AREA_ADDR) + 36])
        self.h_ofs = list(d[n2f(T_AREADATA_H):n2f(T_AREADATA_H) + 4])
        n = sum(AREA_COUNTS)
        lo = d[n2f(T_AREADATA_LO):n2f(T_AREADATA_LO) + n]
        hi = d[n2f(T_AREADATA_HI):n2f(T_AREADATA_HI) + n]
        self.area_ptr = [lo[i] | (hi[i] << 8) for i in range(n)]
        self.sanity()
        self.orig_bscene = bytes(d[n2f(T_BSCENE_DATA):n2f(T_BSCENE_DATA) + 3 * BSCENE_COLS])
        self.chr = None
        self._palette_cache = {}

    def sanity(self):
        d = self.data
        assert self.h_ofs == [0, 3, 25, 28], "area tables not where expected - wrong ROM?"
        for p in self.area_ptr:
            assert 0x8000 <= p < 0x10000
        for off in (0, 36, 72, 108):
            assert d[n2f(T_PALETTES) + off:n2f(T_PALETTES) + off + 3] == b'\x3f\x00\x20'
        for a in (T_SNOW_DAY, T_SNOW_NIGHT):
            assert d[n2f(a):n2f(a) + 3] == b'\x3f\x00\x04', "snow palettes not where expected"
        assert d[n2f(T_BG_COLORS) - 4:n2f(T_BG_COLORS)] == b'\x00\x09\x0a\x04', "BGColorCtrl_Addr not found"

    # area index helpers
    def area_type(self, idx):
        t = 0
        for i, c in enumerate(AREA_COUNTS):
            if idx < c: return i
            idx -= c
        return 3
    def area_label(self, idx):
        t = self.area_type(idx); n = idx - self.h_ofs[t] + 1
        users = []
        for w in range(8):
            cnt = (self.world_ofs[w + 1] if w < 7 else 36) - self.world_ofs[w]
            for s in range(cnt):
                ptr = self.area_addr[self.world_ofs[w] + s]
                if ((ptr >> 5) & 3) == t and (ptr & 31) + self.h_ofs[t] == idx:
                    users.append(f"{w + 1}/{s + 1}")
        u = ("  [world/slot " + ", ".join(users) + "]") if users else "  [bonus/unused slot]"
        return f"{AREA_TYPES[t]} {n}{u}"
    def area_span(self, idx):
        """(file offset of header, size incl. header and $FD)."""
        off = n2f(self.area_ptr[idx]); d = self.data
        i = off + 2
        while d[i] != 0xFD: i += 2
        return off, i + 1 - off
    def load_area(self, idx):
        off, size = self.area_span(idx)
        a = Area(); a.header = list(self.data[off:off + 2])
        a.objs = decode_objects(bytes(self.data[off + 2:off + size]))
        return a
    def save_area(self, idx, area):
        off, size = self.area_span(idx)
        blob = bytes(area.header) + encode_objects(area.objs)
        if len(blob) > size:
            raise ValueError(f"area needs {len(blob)} bytes, only {size} available (over by {len(blob) - size})")
        # pad with harmless trailing $FD bytes (unreachable after the first)
        blob = blob + bytes([0xFD]) * (size - len(blob))
        self.data[off:off + size] = blob
    def area_size_for(self, area):
        return 2 + len(encode_objects(area.objs))

    def write(self, path):
        open(path, 'wb').write(self.data)

    # ---- global background-scenery patterns (shared by every area using that type) ----
    def bscene_pattern(self, bgs):
        """bgs 1-3 -> list of 48 (row, item) pairs; item 0 = empty column."""
        base = n2f(T_BSCENE_DATA) + (bgs - 1) * BSCENE_COLS
        return [(v >> 4, v & 15) for v in self.data[base:base + BSCENE_COLS]]
    def set_bscene(self, bgs, col, row, item):
        if not (1 <= bgs <= 3 and 0 <= col < BSCENE_COLS and 0 <= row < 16 and 0 <= item <= 12):
            raise ValueError("bad background scenery value")
        # item 0 must be a 0 byte: the game skips a column only when the whole byte is 0
        self.data[n2f(T_BSCENE_DATA) + (bgs - 1) * BSCENE_COLS + col] = (row << 4) | item if item else 0
    def revert_bscene(self, bgs=None):
        base = n2f(T_BSCENE_DATA)
        for t in ((bgs,) if bgs else (1, 2, 3)):
            o = (t - 1) * BSCENE_COLS
            self.data[base + o:base + o + BSCENE_COLS] = self.orig_bscene[o:o + BSCENE_COLS]

    # ---- graphics -----------------------------------------------------
    def tables(self):
        d = self.data
        t = {}
        t['bsd'] = list(d[n2f(T_BSCENE_DATA):n2f(T_BSCENE_DATA) + 144])
        t['bsm'] = list(d[n2f(T_BSCENE_MT):n2f(T_BSCENE_MT) + 36])
        t['fsd'] = list(d[n2f(T_FSCENE_DATA):n2f(T_FSCENE_DATA) + 39])
        t['tbits'] = list(d[n2f(T_TERRAIN_BITS):n2f(T_TERRAIN_BITS) + 32])
        t['bq'] = list(d[n2f(T_BRICKQ):n2f(T_BRICKQ) + 14])
        mts = []; p = n2f(T_MT_P0)
        for pal, cnt in enumerate(MT_COUNTS):
            for m in range(64):
                if m < cnt:
                    mts.append(tuple(d[p:p + 4])); p += 4
                else:
                    mts.append((0x24,) * 4)
        t['mt'] = mts   # index = full metatile id (0..255)
        return t

    def nes_color(self, c):
        w = struct.unpack_from('<H', self.data, T_NES_MASTER + (c & 63) * 2)[0]
        return ((w & 31) * 255 // 31, ((w >> 5) & 31) * 255 // 31, ((w >> 10) & 31) * 255 // 31)

    def area_palette(self, atype, fg):
        """Mirror of SMBDIS GetAreaPalette + GetBackgroundColor (header fg bits = bg colour ctrl if >= 4)."""
        d = self.data
        base = n2f(T_PALETTES) + atype * 36 + 3
        if fg == 7: base = n2f(T_PALETTES) + 3 * 36 + 3          # castle palette
        pals = [list(d[base + i * 4:base + i * 4 + 4]) for i in range(4)]
        if fg in (5, 6):                                            # day / night snow: BG palette 0 only
            s = n2f(T_SNOW_DAY if fg == 5 else T_SNOW_NIGHT) + 3
            pals[0] = list(d[s:s + 4])
        univ = d[n2f(T_BG_COLORS) + (fg if fg >= 4 else atype)]
        return pals, univ

    def tile_pixels(self, n):
        """8x8 list of colour indices 0-3 for BG CHR tile n."""
        t = self.data[T_BG_CHR + n * 32:T_BG_CHR + n * 32 + 32]
        rows = []
        for y in range(8):
            p0, p1 = t[2 * y], t[2 * y + 1]
            rows.append([((p0 >> (7 - x)) & 1) | (((p1 >> (7 - x)) & 1) << 1) for x in range(8)])
        return rows


# ---- simulation of the game's area parser ---------------------------------
BRICK = (0x22, 0x51, 0x52, 0x52, 0x88)
SOLID = (0x69, 0x61, 0x61, 0x62)
COIN = (0xC3, 0xC2, 0xC2, 0xC2)
HOLE = (0x87, 0, 0, 0)
TERRAIN_MT = (0x69, 0x54, 0x52, 0x62)
CASTLE = [0, 0x45, 0x45, 0x45, 0, 0, 0x48, 0x47, 0x46, 0, 0x45, 0x49, 0x49, 0x49, 0x45,
          0x47, 0x47, 0x4A, 0x47, 0x47, 0x47, 0x47, 0x4B, 0x47, 0x47, 0x49, 0x49, 0x49, 0x49, 0x49,
          0x47, 0x4A, 0x47, 0x4A, 0x47, 0x47, 0x4B, 0x47, 0x4B, 0x47, 0x47, 0x47, 0x47, 0x47, 0x47,
          0x4A, 0x47, 0x4A, 0x47, 0x4A, 0x4B, 0x47, 0x4B, 0x47, 0x4B]
STAIR_ROW = (3, 3, 4, 5, 6, 7, 8, 9, 10)
STAIR_H = (7, 7, 6, 5, 4, 3, 2, 1, 0)
SHAFT = (0x15, 0x14, 0, 0)
SIDE_TOP = (0x15, 0x1E, 0x1D, 0x1C)
SIDE_BOT = (0x15, 0x21, 0x20, 0x1F)
VPIPE = (0x11, 0x10, 0x15, 0x14, 0x13, 0x12, 0x15, 0x14)
NOTILE = {'lock_w', 'lock', 'lock2', 'frenzy_f', 'frenzy_b', 'frenzy_s', 'loop', 'alter', 'alter_fg', 'raw'}
FIXED_LEN = {'pipe': 1, 'dpipe': 1, 'exitpipe': 3, 'castle': 4, 'intropipe': 3, 'cbridge': 12}
SINGLE = {'cbrick', 'csolid', 'qrow_h_x'}  # handled by "no length": see run()


def _under(buf, own, row, height, mt, oid):
    y = height
    while True:
        if row >= 13: return
        cur = buf[row]
        if cur == 0: draw = True
        elif cur in (0x17, 0x1A): draw = False
        elif cur == 0xC0: draw = True
        elif cur > 0xC0: draw = False
        elif cur != 0x54: draw = True
        else: draw = (mt != 0x50)
        if draw: buf[row] = mt; own[row] = oid
        row += 1
        if row >= 13: return
        y -= 1
        if y < 0: return


def _set(buf, own, row, mt, oid):
    if 0 <= row < 13: buf[row] = mt; own[row] = oid


def _sideways(buf, own, oid, Y, rem):
    v = Y - 2
    if SHAFT[rem] != 0:
        _under(buf, own, 0, v, SHAFT[rem], oid); drawn = True
    else: drawn = False
    _set(buf, own, v + 1, SIDE_TOP[rem], oid)
    _set(buf, own, v + 2, SIDE_BOT[rem], oid)
    return drawn


def simulate(tb, area, ncols):
    """Return (grid[col][row] metatile id, owner[col][row] obj index / -1 scenery / -2 terrain, markers)."""
    atype = area.atype
    terrain = area.terrain; bgs = area.bgscene
    fg = area.fg if area.fg < 4 else 0
    cloud = (area.style == 3); style = 0 if cloud else area.style
    objs = sorted(range(len(area.objs)), key=lambda i: area.objs[i].x)  # stable in list order
    objs = sorted(objs, key=lambda i: (area.objs[i].x, i))
    nxt = 0
    active = []   # [idx, remaining, first]
    grid = []; owner = []; markers = []
    for c in range(ncols):
        buf = [0] * 13; own = [-1] * 13
        page, cp = divmod(c, 16)
        # background scenery
        if bgs:
            off = (0, 0x30, 0x60)[bgs - 1] + (page % 3) * 16 + cp
            v = tb['bsd'][off] if off < len(tb['bsd']) else 0
            if v:
                lo = (v & 15) - 1; hi = v >> 4
                for k in range(3):
                    r = hi + k
                    if r >= 11: break
                    buf[r] = tb['bsm'][lo * 3 + k]
                    if r + 1 == 11: break
        # foreground scenery
        if fg:
            ys = (0, 13, 26)[fg - 1]
            for r in range(13):
                v = tb['fsd'][ys + r]
                if v: buf[r] = v
        # terrain
        mt = TERRAIN_MT[atype]
        if cloud: mt = 0x88
        bits = tb['tbits'][terrain * 2:terrain * 2 + 2]
        for r in range(13):
            if atype == 2 and r == 11: mt = 0x54
            byte = bits[0] if r < 8 else bits[1]
            bit = (byte >> (r if r < 8 else r - 8)) & 1
            if cloud and r >= 8: bit = bit and ((byte >> 3) & 1) and (r == 11)
            if bit: buf[r] = mt; own[r] = -2
        # objects
        running = list(active)
        while nxt < len(objs) and area.objs[objs[nxt]].x == c:
            o = area.objs[objs[nxt]]
            if o.kind in FIXED_LEN: L = FIXED_LEN[o.kind]
            else: L = o.param
            running.append([objs[nxt], L, True]); nxt += 1
        active = []
        for ent in running:
            idx, rem, first = ent
            o = area.objs[idx]
            _run(tb, area, o, idx, c, rem, first, buf, own, style, cloud, atype, markers)
            if _multi(o) and not (o.kind == 'ledge' and style == 2):
                if rem > 0: active.append([idx, rem - 1, False])
            if o.kind == 'alter': terrain, bgs = o.param, o.param2
            elif o.kind == 'alter_fg': fg = o.param if o.param < 4 else 0
        grid.append(buf); owner.append(own)
    return grid, owner, markers


def _multi(o):
    """objects that span Lo+1 columns."""
    k = o.kind
    if k in ('ledge', 'rbrick', 'rsolid', 'rcoin', 'hole', 'pulley', 'bridge_h', 'bridge_m', 'bridge_l',
             'hole_w', 'qrow_h', 'qrow_l', 'stairs'): return True
    return k in FIXED_LEN


def _run(tb, area, o, idx, c, rem, first, buf, own, style, cloud, atype, markers):
    k = o.kind; row = o.row; Lo = o.param
    U = lambda r, h, m: _under(buf, own, r, h, m, idx)
    S = lambda r, m: _set(buf, own, r, m, idx)
    if k in NOTILE:
        markers.append((c, k, idx)); return
    if k == 'ledge':
        if style == 2:   # cannon (single column)
            if not first: return
            seq = [0x64, 0x65] + [0x66] * 14
            for i in range(Lo + 1):
                S(row + i, seq[i])
            return
        if style == 0:
            if first:
                if c == 0: S(row, 0x17); U(row + 1, 15, 0x4C)
                else: U(row, 0, 0x16)
            elif rem == 0: U(row, 0, 0x18)
            else: S(row, 0x17); U(row + 1, 15, 0x4C)
        else:
            if first: U(row, 0, 0x19); return
            if rem == 0: U(row, 0, 0x1B); return
            half = Lo >> 1
            S(row, 0x1A)
            if rem == half:
                S(row + 1, 0x4F); U(row + 2, 15, 0x50)
    elif k == 'rbrick': U(row, 0, BRICK[4 if cloud else atype])
    elif k == 'rsolid': U(row, 0, SOLID[atype])
    elif k == 'rcoin': U(row, 0, COIN[atype])
    elif k == 'cbrick': U(row, Lo, BRICK[atype])
    elif k == 'csolid': U(row, Lo, SOLID[atype])
    elif k in ('pipe', 'dpipe'):
        y = rem + (0 if k == 'pipe' else 4)
        S(row, VPIPE[y]); U(row + 1, max(Lo - 1, 0), VPIPE[y + 2])
    elif k in ('q_power', 'q_coin', 'h_coin', 'h_1up'):
        U(row, 0, tb['bq'][('q_power', 'q_coin', 'h_coin', 'h_1up').index(k)])
    elif k in ('b_power', 'b_vine', 'b_star', 'b_coins', 'b_1up'):
        i = ('b_power', 'b_vine', 'b_star', 'b_coins', 'b_1up').index(k) + 4
        U(row, 0, tb['bq'][i + (0 if atype == 1 else 5)])
    elif k == 'wpipe': S(row, 0x6B); S(row + 1, 0x6C)
    elif k == 'empty': U(row, 0, 0xC4)
    elif k == 'spring': S(row, 0x67); S(row + 1, 0x68)
    elif k == 'hole': U(8, 15, HOLE[atype])
    elif k == 'pulley': S(0, 0x42 if first else (0x43 if rem == 0 else 0x41))
    elif k in ('bridge_h', 'bridge_m', 'bridge_l'):
        r = {'bridge_h': 6, 'bridge_m': 7, 'bridge_l': 9}[k]
        S(r, 0x0B); U(r + 1, 0, 0x63)
    elif k == 'hole_w': S(10, 0x86); U(11, 1, 0x87)
    elif k in ('qrow_h', 'qrow_l'): S(3 if k == 'qrow_h' else 7, 0xC0)
    elif k == 'rope': U(0, 15, 0x40)
    elif k == 'balrope': U(1, 15, 0x44); U(1, Lo, 0x40)
    elif k == 'castle':
        start = Lo; y = rem; cnt = 0x0B; r = start
        while r < 11:
            if y < len(CASTLE): S(r, CASTLE[y])
            r += 1
            if cnt: y += 5; cnt -= 1
        if c // 16 != 0:
            if rem == 1: S(10, 0x52)
            elif start == 0 and rem == 3: S(10, 0x52)
    elif k == 'stairs':
        j = Lo - rem
        ctrl = 8 - j
        if 0 <= ctrl <= 8: U(STAIR_ROW[ctrl], STAIR_H[ctrl], 0x61)
    elif k == 'exitpipe': _sideways(buf, own, idx, Lo, rem)
    elif k == 'flagball': U(2, Lo, 0x6D)
    elif k == 'intropipe':
        if _sideways(buf, own, idx, 10, rem):
            for r in range(7): buf[r] = 0
            S(7, VPIPE[rem])
    elif k == 'flagpole': S(0, 0x24); U(1, 8, 0x25); S(10, 0x61)
    elif k == 'axe': U(6, 0, 0xC5)
    elif k == 'chain': U(7, 0, 0x0C)
    elif k == 'cbridge': U(8, 0, 0x89)


def make_area_for_render(rom, idx, area):
    area.atype = rom.area_type(idx)
    return area


class Renderer:
    """Metatile -> PIL image with per-area palette caching."""
    def __init__(self, rom):
        from PIL import Image
        self.Image = Image
        self.rom = rom
        self.tb = rom.tables()
        self._tiles = {}
        self._mt = {}
        self._key = None

    def reload_tables(self):
        """Call after editing global tables (e.g. background scenery patterns)."""
        self.tb = self.rom.tables(); self._mt = {}; self._key = None

    def set_palette(self, atype, fg):
        key = (atype, fg)
        if key != self._key:
            self._key = key; self._mt = {}
            self.pals, self.univ = self.rom.area_palette(atype, fg)

    def _tile(self, n):
        t = self._tiles.get(n)
        if t is None:
            t = self._tiles[n] = self.rom.tile_pixels(n)
        return t

    def metatile(self, mt):
        im = self._mt.get(mt)
        if im is not None: return im
        pal = self.pals[mt >> 6]
        cols = [self.rom.nes_color(self.univ)] + [self.rom.nes_color(c) for c in pal[1:]]
        im = self.Image.new('RGB', (16, 16))
        px = im.load()
        tl, bl, tr, br = self.tb['mt'][mt]
        for (tile, ox, oy) in ((tl, 0, 0), (bl, 0, 8), (tr, 8, 0), (br, 8, 8)):
            for y, row in enumerate(self._tile(tile)):
                for x, v in enumerate(row):
                    px[ox + x, oy + y] = cols[v]
        self._mt[mt] = im
        return im

    def render(self, area, ncols):
        grid, owner, markers = simulate(self.tb, area, ncols)
        self.grid = grid
        self.set_palette(area.atype, area.fg)
        img = self.Image.new('RGB', (ncols * 16, 13 * 16), self.rom.nes_color(self.univ))
        for c, col in enumerate(grid):
            for r, mt in enumerate(col):
                if mt: img.paste(self.metatile(mt), (c * 16, r * 16))
        return img, owner, markers


def level_columns(area):
    mx = max([o.x for o in area.objs] + [0])
    return (mx // 16 + 1) * 16 + 16
