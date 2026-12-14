# Tile graphics in base/smb_snes_clean.sfc (2026-12-14)

HiROM, file = (bank & 0x3F) << 16 | addr. Nothing below is compressed: every set is DMA'd raw from ROM.

## 1. Game CHR (SMB1 NES CHR, converted to SNES 4bpp) — CONFIRMED
- File 0x300000-0x303FFF (16 KiB), SNES $F0:0000-$F0:3FFF. 512 tiles, SNES 4bpp planar (32 B/tile).
  Bitplanes 2/3 are zero in all 512 tiles, so each pixel uses colours 0-3 of its 16-colour palette.
  - 0x300000-0x301FFF = NES pattern table 0 (sprites: Mario, enemies, score digits, "1UP").
  - 0x302000-0x303FFF = NES pattern table 1 (BG: font 0-9 A-Z, bricks, blocks, clouds, title logo pieces).
  - To get tile N of the NES CHR: file offset = 0x300000 + N*32 (N = 0..511).
- Loaded once at boot by code at file 0x208AAD ("ADDITIONAL..STUFF.TO.PREP"):
  VMAIN=$80, DMA0 mode 1 -> $2118, VRAM word $0000, source $F0:0000, size $4000, then $420B=1.
  It is reached via BRL from 0x2089C1 right after the palette-table MVN.
- PPU setup (0x208170 and 0x20879F): BGMODE=1, OBSEL=$00 (OBJ tiles at VRAM word $0000),
  BG12NBA=$11 (BG1/BG2 tiles at word $1000), BG1 map $2107=$29 (word $2800, 64x32), BG2 map $2000, TM=$11.
- Renders: scratchpad chr_sprites_0x300000.png and chr_bg_0x302000.png.
- No NES-format (8+8 interleaved) copy of the CHR exists in the ROM. The conversion was done offline.

## 2. Palettes for the game
- NES master palette as 64 BGR15 words: file 0x208A14-0x208A93. At boot, MVN at 0x2089AA copies
  file 0x2089C4..0x208A93 to WRAM $7E:1F30, so the palette ends up at $7E:1F80.
  Checked: entry $22 is (88,144,248) sky blue, $0F is black, $30 is white.
- The game's own NES palette data still lives in the NES PRG (0x218000+). It is written through the emulated $3F00
  path. "CGRAM.IN.VBLANK" (around file 0x22FF00) looks up $1F80 and maps the NES palette slot to CGRAM with the
  table at file 0x218EA0: BG pals 0-3 -> CGRAM $00/$10/$20/$30, sprite pals 0-3 -> CGRAM $80/$90/$A0/$B0.

## 3. Boot intro "SUPER NINTENDO / MSU1" screen — CONFIRMED (composite render matches)
- Code at 0x20828C, run in Mode 3 (set at 0x2083ED: BGMODE=3, BG1 map word $3000, BG1 tiles $0000).
- Tiles 0x3F0000-0x3F5BFF (8bpp, 368 tiles, $FF:0000) -> VRAM $0000
- Tilemap 0x3F5C00-0x3F63FF (32x32) -> VRAM $3000
- Palette 0x3F6400-0x3F65FF (256 colours) -> CGRAM (DMA continues from the same source pointer)
- Render: scratchpad intro_composite_0x3F0000.png

## 4. "No MSU-1" copyright screen
- Code at 0x20853B (Mode 1, BG12NBA=$10). DMA $FF:CC00, $3400 bytes -> VRAM word $1000.
- File 0x3FCC00-0x3FEBFF: 4bpp font (0-9, A-Z, punctuation, (c), logo pieces). Only the first ~45 tiles are used.
- The rest of the DMA (0x3FEC00-0x3FFFFF) lands at VRAM $2000+ (the BG2/BG1 map area), so it is probably a tilemap
  (guess, not checked). The palette is written directly in code: colour 2 = $7FFF white.
- Render: scratchpad r3FCC00_s4.png

## Other
- 0x3F6600-0x3FCBFF is all zero. 0x210000-0x217FFF is also all zero (the earlier "31 KB non-zero" note was wrong).
- Title-screen DMAs at 0x229E2C ($A2:9EC6 -> WRAM, $A2:A800 -> $2119 high bytes) carry tilemap and attribute data,
  not tiles.

## Editing outline
Decode 4bpp: for row y, p0 = t[2y], p1 = t[2y+1], p2 = t[16+2y], p3 = t[17+2y]; pixel = bits (7-x) of those.
For the game CHR, export 0x300000-0x303FFF to a 4-colour indexed PNG (16 tiles wide). Re-encode only planes 0/1,
keep planes 2/3 zero, and write to a COPY of the ROM. The size is fixed, so no pointer changes are needed.
Tools: scratchpad tiles.py (renderer) and intro.py (composite).
