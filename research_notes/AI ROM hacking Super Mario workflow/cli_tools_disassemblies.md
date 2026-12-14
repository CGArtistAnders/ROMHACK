# CLI ROM hacking tools, assemblers, patch formats and disassemblies for SNES Super Mario (SMAS SMB1, with SMW for comparison)

Research date: 2026-12-14. Sources fetched live where noted; items marked "(unverified)" come from secondary pages or background knowledge and should be checked against `--help` / official docs before use.

## Asar, Flips/BPS/IPS, scripting libs and alternative assemblers

### Takeaway
Asar v1.91 (MIT, RPGHacker) is the de facto SNES patch assembler and is fully CLI-drivable: `asar.exe [options] patch.asm rom.sfc`. It patches an existing ROM in place, so it suits a reproducible "base ROM + asm sources -> built ROM -> BPS diff" pipeline. Flips (GPL-3.0) is the standard BPS/IPS creator/applier. It is archived and read-only since May 2025 but still works. Python packages (vidua, ips-util, python-bps-continued, MioROM) give scriptable patching without Flips.

### Cited Findings
**Asar**
- Official repo: github.com/RPGHacker/asar. Latest release listed is **v1.91, "Minor bugfix release"**. Before it came v1.90 ("Large feature release") and v1.90 RC 1, which says it prepares for "a smooth-ish transition to Asar 2.0". The releases page shows no Asar 2.0 beta release, though an Asar 2 beta manual is hosted. — [Asar releases](https://github.com/RPGHacker/asar/releases); [Asar 2 beta manual](https://rpghacker.github.io/asar/asar_2_beta/print.html)
- Asar was originally by Alcaro and is based on xkas v0.06 by byuu. It is MIT-licensed and supports 65c816, SPC700 and Super FX. It can patch existing ROMs or build new ones from scratch. — [SlackBuilds asar 1.91](https://slackbuilds.org/repository/15.0/development/asar/); [retrotool-asar on PyPI](https://pypi.org/project/retrotool-asar/)
- A PyPI wheel (`retrotool-asar`) bundles an asar 1.91 binary, tagged `asar-v1.91`. It could be installed with `pip install retrotool-asar` to get asar onto a machine without manual download (unverified whether the wheel includes a Windows build). — [retrotool-asar](https://pypi.org/project/retrotool-asar/)
- CLI syntax: `asar.exe [options] {asm_file} [rom_file]`. — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- CLI options from the 1.9 manual:
  - `--version`
  - `-v`/`--verbose`
  - `--no-title-check`: disables input ROM title and checksum verification when patching an existing ROM
  - `--pause-mode={never|on-error|on-warning|always}`: default is `never`, which is good for automation
  - `-I{path}`/`--include {path}`
  - `-D{identifier}[=value]`/`--define`
  - `--symbols={none|wla|nocash}` and `--symbols-path={path}`
  - `-w{name}`/`-wno{name}`
  - `--fix-checksum={on/off}`: overrides the context-based default for checksum generation
  - `--error-limit={n}`: default 20

  — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- ROM file handling: if the ROM file does not exist, Asar creates a new ROM. If it is omitted, Asar looks for `asm_name.sfc`/`.smc`. Asar treats **`.smc` as headered and `.sfc` as unheadered**, and a headered `.sfc` or unheadered `.smc` must be renamed before use. — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- Mapping modes are set in source, not on the CLI: `lorom`, `hirom`, `exlorom`, `exhirom`, `sa1rom [b1,b2,b3,b4]`, `fullsa1rom`, `sfxrom`, `norom`. If none is set, Asar tries to detect the mode from the output ROM and falls back to `lorom`. — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- Asar exposes labels through a DLL API (asar.dll), which is usable from Python/C# bindings. — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- The SMWDisX README says asar is available from the SMW Central tools section, and the official GitHub releases page lists 3 assets per release (asset names were not visible in the fetch). — [SMWDisX](https://github.com/IsoFrieze/SMWDisX); [Asar releases](https://github.com/RPGHacker/asar/releases)

**Flips (Floating IPS)**
- Repo: github.com/Alcaro/Flips, GPL-3.0. It is in maintenance mode and was **archived (read-only) on 21 May 2025**. The README now opens with a satirical notice pointing to a "human-friendly fork". Release binaries are auto-built per commit. Linux users can get it from Flathub as `com.github.Alcaro.Flips`. — [Alcaro/Flips](https://github.com/Alcaro/Flips)
- Flips runs as a pure CLI or with a GUI. The README warns that "Windows CLI use from interactive prompts is slightly screwy, due to OS limitations". Usage is documented through `flips --help`. — [Alcaro/Flips](https://github.com/Alcaro/Flips)
- The author recommends BPS over IPS. BPS creates the smallest patches of any known tool and carries source/target checksums. — [Alcaro/Flips](https://github.com/Alcaro/Flips)
- Typical syntax (unverified, from a third-party man page): `flips --create [original.rom] [modified.rom] [patch.ips]` and `flips --apply [patch.bps] [input] [output]`. — [linuxcommandlibrary flips](https://linuxcommandlibrary.com/man/flips)
- Forks: mrexodia/Flips, orbea/Flips, Kekun/Flips. — [mrexodia/Flips](https://github.com/mrexodia/Flips); [orbea/Flips](https://github.com/orbea/Flips)

**Python / JS patch libraries**
- `vidua` (PyPI) applies BPS and IPS, with a CLI script and library API (`bps.patch`). — [vidua](https://pypi.org/project/vidua)
- Other packages:
  - `ips-util`: IPS only, CLI plus `Patch.load`. — [ips-util](https://pypi.org/project/ips-util)
  - `python-ips`: API, CLI and WinForms. — [python-ips](https://pypi.python.org/project/python-ips/)
  - `ips.py` — [ips.py](https://github.com/friedkeenan/ips.py)
  - `python-bps-continued`: BPS toolkit for validation and disassembly. — [python-bps-continued](https://libraries.io/pypi/python-bps-continued)
  - `patchlib`: IPS, partial BPS. — [patchlib](https://pypi.org/project/get-patchlib)
  - `MioROM`: framework with native IPS/BPS creators and appliers. — [MioROM](https://pypi.org/project/miorom/)
  - `qromp`: Python IPS/BPS tool. — [qromp](https://github.com/qalle2/qromp)
  - RomPatcher.js (Node/browser, by marcrobledo). — [rompatcher.js](https://docsearch.algolia.com/mcp/docs/repo/marcrobledo/rompatcher.js)
- I did not check the maintenance status or download counts of these libraries.

**Alternatives and related tools**
- SMAS-Hacks (Maseya) ships `xkas.exe` and an `xkas_inserter.bat`. Older SMAS work used xkas, Asar's ancestor. — [Maseya/SMAS-Hacks](https://github.com/Maseya/SMAS-Hacks)
- DiztinGUIsh is a SNES disassembler/tracer GUI that can export asm for Asar-style rebuilds. — [DiztinGUIsh help](https://github.com/IsoFrieze/DiztinGUIsh/blob/master/DiztinGUIsh/dist/HELP.md)
- Advanced SNES ROM Utility handles header and checksum fixing and SMC header add/remove. — [Advanced-SNES-ROM-Utility](https://github.com/Dom-aka-Doke/Advanced-SNES-ROM-Utility)

### Inferences
- The best agent workflow is to keep `src/*.asm` in git and copy the clean base `.sfc` to `build/smas.sfc`. Then run `asar --pause-mode=never --fix-checksum=on --symbols=wla src/main.asm build/smas.sfc` and `flips --create --bps base.sfc build/smas.sfc dist/hack.bps`. All steps are non-interactive, exit codes signal errors, and a hash check of the base ROM makes the run reproducible.
- Because Flips is archived and has Windows CLI quirks, `vidua` or `python-bps-continued` (or a small custom BPS writer) are worth keeping as fallbacks. Run Flips with explicit arguments, not interactively.
- ca65 (cc65) and WLA-DX can both target 65816 and are better for from-scratch builds. For patching an existing commercial ROM, the Asar/xkas lineage dominates, and every SMW/SMAS disassembly found targets Asar or xkas. I did not research ca65/WLA-DX further because no SMAS project uses them.

### Gaps
- I could not confirm the exact v1.91 release year or the asset filenames from the releases page; the page showed only "13 Mar". Asar 2.0 status beyond the hosted beta manual is unknown.
- I could not fetch Flips' exact `--help` output. Flag spellings (`-a/--apply`, `-c/--create`, `-b/--bps`, `-i/--ips`, `--exact`) are background knowledge only and need verifying locally.
- The name and URL of the "human-friendly fork" that the Flips README points to were not captured.

## Public disassemblies: SMAS / SMB1 SNES, and SMW

### Takeaway
The only public SMAS disassembly is Maseya/SMAS-Disassembly (Asar, Windows asar.exe included). It is a work in progress, not stated to be byte-matching, and its README warns that adding or removing code may break the ROM. Community posts from Oct 2025 to Mar 2026 confirm there is still no thorough SMAS disassembly. SMWDisX (Asar 1.91) is the polished reference model: it builds 5 SMW versions with a `PATCH.bat`, plus an optional exact-match check against your own ROMs.

### Cited Findings
- **Maseya/SMAS-Disassembly** covers these ROM ranges:
  - `$008000-$02FFFF`: title, hall and game-select screens
  - `$038000-$0CFFFF`: **Super Mario Bros.**
  - `$0D8000-$10FFFF`: Lost Levels
  - `$118000-$15FFFF`: SMB2
  - `$208000-$2AFFFF`: SMB3

  The README says it "can be built in asar (Windows EXE provided in Assembly folder)" and mentions plans for xkas support. It includes a Visual Studio solution and VS Code build tasks, and the emulator path is set via `launch.json` or `DEFAULT_DEBUG_SNES_EMU_PATH`. — [Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly)
- Its status is WIP: the assemble-able version "is not perfect and adding/removing code may break the ROM entirely". The TODO list is dated 6 Feb 2017. The README states no license, region or byte-match claim. It has 127 commits and about 27 stars. — [Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly); [ecosyste.ms entry](https://awesome.ecosyste.ms/projects/github.com%2FMaseya%2FSMAS-Disassembly)
- NESdev "SMAS Hacking" thread (started 25 Oct 2025):
  - Users asked whether any reliable, thorough SMAS disassembly exists, and the reply was "I too wish I knew of any better SMAS disassemblies!"
  - Users point to Maseya's repo (for example, SMB2J code at `Assembly/SMB2J/code/b0D/_b0D.asm`).
  - A Mar 2026 post discusses SMAS Podoboo init code at `$03:C6A4`, which is SMB1 bank `$03`.

  — [NESdev SMAS Hacking thread](https://forums.nesdev.org/viewtopic.php?p=305112)
- A 2020 leak included SMAS-related `.asm` files, documented on TCRF. These are leaked Nintendo material and should not be used in a public project. — [TCRF Development:SMAS](https://tcrf.net/Development:Super_Mario_All-Stars)
- A news report describes a modder who disassembled dozens of SNES games, including SMAS and SMAS+SMW. I did not verify the details. — [Gaming Reinvented](https://gamingreinvented.com/news/modder-disassembles-dozens-of-classic-snes-games)
- NES SMB1 disassemblies such as smb1base (described as a "ROM hacking friendly version of SMB1") are close logic references, because SMAS SMB1 is a port of the NES code. — [jroweboy/smb1base](https://github.com/jroweboy/smb1base); [NESdev SMB1 hacking thread](https://forums.nesdev.org/viewtopic.php?t=24108)
- **SMWDisX** (IsoFrieze / Dotsarecool) requires Asar v1.91. To build:
  1. Put `asar.exe` next to `PATCH.bat`.
  2. Set `!_VER` in `smw.asm`.
  3. Run `PATCH.bat` (or `PATCH.sh` on Linux), which outputs `smw.smc`.
  4. Optionally drop in `comparison_J.smc`, `comparison_U.smc` and so on, and the script reports whether the build matches exactly.

  It supports J, U, E1.0, E1.1 and Super System. Its structure is `bank_00.asm`–`bank_0F.asm`, `constants.asm`, `macros.asm`, `rammap.asm`, `hardware_registers.asm`, `freespace.txt`, `differences.txt`, per-version `.sym` files and data folders (`gfx/`, `lvl/`, `sfx/`, …). The README claims all 5 versions "assemble and play exactly like they should" but publishes no checksums. — [IsoFrieze/SMWDisX](https://github.com/IsoFrieze/SMWDisX)
- SnesLab maintains a list of SMW disassemblies. — [SnesLab list](https://sneslab.net/wiki/List_of_Super_Mario_World_disassemblies)
- snesrev/smw is a C reimplementation of SMW, a different approach that uses the ROM for assets. — [snesrev/smw](https://github.com/snesrev/smw)

### Inferences
- For SMAS SMB1 there is no clean "edit source -> rebuild whole ROM" path today. The practical approach is **patch-on-top**: Asar patches that `org` into specific addresses of the original ROM, using Maseya's disassembly and the NES SMB1 disassembly as reading references and labels. Do not rebuild from Maseya's sources.
- SMWDisX's `PATCH.bat` plus exact-match comparison is a good template for verifying any SMAS rebuild, if one is attempted.

### Gaps
- I did not verify whether Maseya's SMAS-Disassembly currently byte-matches any SMAS revision, or which region and revision it targets. The README is silent and I did not build it.
- The last commit date of SMAS-Disassembly was not visible.

## Editors with CLI/headless capability, and how SMAS SMB1 level data is stored

### Takeaway
No SMAS SMB1 editor has a CLI. Brutario (Maseya/bonimy, .NET 8 WinForms, Windows only, alpha) is the only dedicated SMAS SMB1 level editor. Lunar Magic is SMW-only for practical purposes; versions before 1.43 also opened SMAS+SMW. The SMAS SMB1 level format is documented (MushROMs doc): uncompressed byte streams of objects and sprites, located through pointer tables in bank `$04`. An agent can therefore read and write levels directly with a Python script plus Asar `org`/`db`.

### Cited Findings
- **Brutario** is "A level editor for SMB1 Super Mario All-Stars". It is a .NET 8.0 / C# 12 WinForms app (Windows), with Linux support "at some point". It has 61 commits, no releases on the repo page, 31 open issues and about 12 stars, and the main programmer is bonimy. CLI or headless mode is not mentioned. — [Maseya/Brutario](https://github.com/Maseya/Brutario)
- Brutario was announced Aug 2024 as a preview, tag `c3-alpha`. It succeeds MushROMs, the author's earlier SMAS SMB1 editor, and the name means "Brute-force mario editor". — [r/romhacking post](https://axebps-redlib.hf.space/r/romhacking/comments/1f1riri/introducing_a_level_editor_for_super_mario)
- Maseya/SMAS-Hacks ("In-game changes to Super Mario All-Stars to increase editability") is an xkas-based patch set with an `SMB1` folder. — [Maseya/SMAS-Hacks](https://github.com/Maseya/SMAS-Hacks)
- **Lunar Magic** is the main SMW editor, and versions before 1.43 also allowed editing SMAS+SMW (the SMW part only, not SMB1). — [Wikipedia: Lunar Magic](https://Www.wikipedia.org/wiki/Lunar_Magic); [SnesLab LM](https://sneslab.net/wiki/Lunar_Magic)
- SMW Editor is an open-source, multi-platform effort toward a Lunar Magic alternative, and it hosts SMW ROM docs, for example the internal ROM header. — [SMW-Editor/smw-editor](https://github.com/SMW-Editor/smw-editor); [SMW ROM internal header doc](https://smw-editor.github.io/docs/smw-rom/internal-rom-header)
- **SMAS SMB1 level format** (MushROMs "SMB1 Level Format.md", SNES addresses):
  - **Area header (2 bytes):**
    - `TTYYYBBB`: start time, player Y, layer-1 background
    - `SSPPFFFF`: scenery, platform type, floor pattern
  - **Objects (2 bytes):**
    - `XXXXYYYY` / `PSSSVVVV`: P = new-page flag, S = subcommand, V = variant
    - Misc objects C/D/E are 2 bytes. **Misc F is 3 bytes**, an SNES addition that holds castle tiles.
    - The object list ends with **`0xFD`**.
  - **Sprites (enemies, 2 bytes):**
    - `XXXXYYYY` / `PHCCCCCC`: H = hard-mode flag, C = sprite code 0x00–0x3E
    - A 3-byte area pointer (low nibble 0xE) is `XXXX1110` / `PAAAAAAA` / `WWWSSSSS`: A = area, W = minimum world, S = start screen.
    - The sprite list ends with **`0xFF`**.

  — [MushROMs SMB1 Level Format](https://github.com/bonimy/MushROMs/blob/master/doc/SMB1%20Level%20Format.md)
- **Pointer tables (bank `$04`):**

  | Item | Address |
  |---|---|
  | Area number routine | `$04:C00B` |
  | World offset table | `$04:C11C` |
  | Area number table | `$04:C124` |
  | Area data routine | `$04:C041` |
  | Sprite offset table | `$04:C148` |
  | Sprite pointer low bytes | `$04:C14C` |
  | Sprite pointer high bytes | `$04:C16E` |
  | Sprite data bank (hardcoded) | `$04:C06C` |
  | Sprite pointer in RAM | `$7E:00FD` |
  | Object offset table | `$04:C190` |
  | Object pointer tables | `$04:C194` / `$04:C1B6` |
  | Object data bank (hardcoded) | `$04:C09C` |
  | Object pointer in RAM | `$7E:00FA` |

  For example, W1-1 is area 0x25, with its sprite data at `$04:C369` and its object data at `$04:CE2F`. The doc does not mention compression. — [MushROMs SMB1 Level Format](https://github.com/bonimy/MushROMs/blob/master/doc/SMB1%20Level%20Format.md)
- SMW Central has an SMAS memory map at `?p=memorymap&game=smas`. A NESdev user calls it "incomplete", and it returned a copyright/anti-bot interstitial to automated fetch. — [NESdev thread](https://forums.nesdev.org/viewtopic.php?p=305112); [SMWC SMAS memory map](https://www.smwcentral.net/?p=memorymap&game=smas)

### Inferences
- In LoROM, SNES `$04:C000` corresponds to file offset `0x04*0x8000 + (0xC000-0x8000) = 0x24000` in an unheadered `.sfc`, or `0x24200` with a 512-byte copier header. This follows from the standard LoROM formula (see the next section) and has not been tested against the ROM here.
- Because the level streams are uncompressed with terminators, an agent can write a Python extractor/assembler: read the pointer tables, decode the streams to JSON/YAML, edit them, re-encode, and emit an Asar patch (`org $04xxxx : db ...`) or write the bytes directly. If a level grows, the data must be relocated to free space and the pointer tables updated. The bank bytes at `$04:C06C`/`$04:C09C` are hardcoded, so all levels must share one bank unless the code is patched.
- The project's own debugger notes (memory file `snes9x_findings.md`) should be reconciled with these addresses.

### Gaps
- I found no source on SMAS graphics compression (format and decompressor address) or on how the SMAS SMB1 enemy and graphics tables differ by region or revision.
- Lunar Magic's command-line switches (for example, `-ImportLevel` and `-ExportLevel`, which exist per community knowledge) could not be verified from the official page. The fetched FuSoYa page did not list them, and in any case they are irrelevant to SMAS SMB1.
- I did not verify whether the MushROMs addresses are for the US 1.0 SMAS or another revision.

## Best practice: header/checksum, LoROM/HiROM, SMC headers, patching without committing ROMs

### Takeaway
SMAS is a **2 MiB LoROM, SlowROM, 8 KiB SRAM ROM, normally unheadered**. Data Crystal lists header checksum `0xAA5C` and CRC32 `925637C7`. To keep builds reproducible: keep the ROM out of git, verify its hash before building, let Asar fix the checksum, and distribute only BPS patches.

### Cited Findings
- Data Crystal on SMAS: LoROM, no header, checksum 0xAA5C ("good"), CRC32 925637C7, 2 MiB, 8 KiB battery SRAM, 200 ns SlowROM, revision 1.0. The page is a stub, and this is the only source found for these values. — [Data Crystal SMAS](https://datacrystal.tcrf.net/wiki/Super_Mario_All-Stars)
- The SNES internal checksum is a 16-bit sum of all ROM bytes, with some portions possibly repeated for non-power-of-two sizes. Checksum plus complement must equal `$FFFF`. — [SNESdev wiki ROM header](https://snes.nesdev.org/wiki/ROM_header)
- Asar's checksum generation depends on context and can be forced with `--fix-checksum=on|off`. `--no-title-check` skips input title and checksum verification. Asar infers headered or unheadered from the extension (`.smc` = headered, `.sfc` = unheadered). — [Asar 1.9 manual](https://rpghacker.github.io/asar/asar_19/manual)
- BPS stores source and target CRCs, so applying the patch to the wrong base ROM fails loudly. This is why Flips' author recommends BPS. — [Alcaro/Flips](https://github.com/Alcaro/Flips)
- SNES memory map reference for the LoROM and HiROM layouts. — [Wikibooks SNES memory map](https://en.wikibooks.org/wiki/Super_NES_Programming/SNES_memory_map)
- SMWDisX's `.gitignore` plus the "drop in your own `comparison_X.smc`" pattern keeps ROMs out of the repo while still allowing exact-match verification. — [IsoFrieze/SMWDisX](https://github.com/IsoFrieze/SMWDisX)

### Inferences
- **LoROM address math** (standard, cross-check with the SNESdev wiki):
  - file offset = `(bank & 0x7F) * 0x8000 + (addr - 0x8000)`, where addr is `$8000–$FFFF`
  - add `0x200` if a 512-byte copier header is present
  - detect a header with `filesize % 0x8000 == 0x200` (for SMAS, 2,097,152 vs 2,097,664 bytes)
  - the LoROM internal header sits at file offset `0x7FC0`
- **Recommended repo layout for an agent:**
  - `base/` is gitignored. The README documents the expected CRC32 `925637C7` (per Data Crystal) and SHA-1, which still needs verifying locally.
  - `src/` holds `.asm` patches and level JSON.
  - `tools/` holds asar.exe and flips.exe, pinned by version and hash, or fetched by a script.
  - `build.ps1` does the following:
    1. Verifies the base hash and strips any SMC header.
    2. Copies the base to `build/`.
    3. Runs `asar --fix-checksum=on --pause-mode=never`.
    4. Runs `flips --create --bps`.
    5. Optionally launches the emulator, for example snes9x (already in this repo) or Mesen2 for debugging.
- Commit only BPS/IPS patches, asm and data, never `.sfc`/`.smc` files. Add `*.sfc`, `*.smc` and `*.srm` to `.gitignore`.
- Strip a copier header with PowerShell: `$b=[IO.File]::ReadAllBytes('in.smc'); [IO.File]::WriteAllBytes('out.sfc',$b[512..($b.Length-1)])`. Or rename the file to `.smc` so Asar handles the header.

### Gaps
- I did not verify per-region SMAS CRC32/SHA-1 values (US, JP, EU, and any revision differences) beyond Data Crystal's single CRC32. No-Intro DAT values were not fetched.
- I did not confirm whether Asar auto-detects the mapper for SMAS without a `lorom` directive. Patches should declare `lorom` explicitly.
