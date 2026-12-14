# MCP servers and agent integrations for emulators, ROM hacking and reverse engineering (as of Dec 2026)

Note on sourcing: star counts and stats come from GitHub pages or registry listings fetched on 2026-12-14. Most pages did not show a last-commit date, so "last update" is usually unknown. Registry star counts often disagree with GitHub.

## Q1. Which MCP servers already exist for emulators (Mesen2, BizHawk, RetroArch, snes9x, PyBoy, mGBA, generic or SNES-specific)?

### Takeaway
Several usable SNES-capable options exist. The best fits for a Windows SNES ROM-hacking loop are **romdev** (MCP server that builds with asar and runs a snes9x/bsnes libretro core, Windows supported), **mcp-bizhawk** (BizHawk Lua bridge, tested on SNES), **emucap** (Mesen2 adapter, Windows release builds), and the Mesen-based tools **mesen-for-ai** (MCP, Linux-oriented) and **mesen-agent** (headless Mesen2 CLI for agents, Windows builds, not MCP). I found no MCP server that drives snes9x standalone, the emulator this repo ships (snes9x 1.60).

### Cited Findings

**SNES-capable, ranked by fit**

- **romdev** (monteslu/romdev). An MCP and HTTP server described as a "suite of tools and mcp server for quickly making retro console roms and romhacks". It exposes 38 tools, each a verb with an operation axis (e.g. `memory({op:'search'})`). It builds with per-platform toolchains, converts assets, runs libretro cores compiled to WASM, and offers breakpoints, disassembly, cheat-database RAM maps, decompilation through Rizin and Ghidra, static recompilation and performance measurement. — [GitHub](https://github.com/monteslu/romdev)
  - SNES row: C via PVSnesLib and 65816 assembly via **asar**, both rated "Medium" for build and hack. Core is **snes9x**, with bsnes as the alternate. It covers 19 systems. — [GitHub](https://github.com/monteslu/romdev)
  - Install: Node 24+, `npx romdevtools` serves at `http://127.0.0.1:7331`. For Claude Code: `claude mcp add --transport http romdev http://127.0.0.1:7331/mcp`. Runs on Linux, Windows and macOS. License MIT (bundled parts keep their own licenses). 56 stars, 7 forks, 1,290 commits, 2026 copyright. — [GitHub](https://github.com/monteslu/romdev)
- **mcp-bizhawk** (dmang-dev/mcp-bizhawk). MIT. Tools: `bizhawk_ping`, `bizhawk_get_info`, `bizhawk_list_memory_domains`, 8/16/32-bit read and write, byte-range read/write (up to 4096 bytes), button press, frame advance, pause/unpause, reset, screenshot, save/load state. Memory tools take an optional `domain` (SNES domains: `WRAM`, `VRAM`, `CARTROM`, `CARTRAM`). — [GitHub](https://github.com/dmang-dev/mcp-bizhawk)
  - Bridge: the transport is inverted. The MCP server listens on TCP `127.0.0.1:8766` and `lua/bridge.lua` inside BizHawk connects once per frame, which adds about one frame (~16 ms) of latency. Needs BizHawk 2.6.2+, tested on 2.11.1 with Super Metroid (SNES). Install with `npm install -g mcp-bizhawk` or `npx -y mcp-bizhawk`, Node 22+. Docs use Windows paths (`EmuHawk.exe`, `%APPDATA%`). 7 stars, 82 commits. — [GitHub](https://github.com/dmang-dev/mcp-bizhawk)
- **emulator-mcp** (KanonZombie/emulator-mcp). "Deterministic BizHawk control over MCP" for GB/GBC, Genesis, NES and SNES. Python (`pip install .`, then `emulator-mcp init .emulator-mcp`). Tools: `emulator_status`, `emulator_read_memory`, `emulator_step`, `emulator_tap`/`hold`/`release`, `emulator_reset`, `emulator_screenshot`, `emulator_save_state`/`load_state`, `emulator_create_baseline`/`load_baseline`, `emulator_run_scenario` (JSON scenarios for repeatable checks), plus pair-diff and contact-sheet tools. The bridge (`bizhawk/bridge.lua`) swaps atomic files with the server, with no socket and no plugin, and BizHawk stays paused between commands. The docs are written for Windows/PowerShell. MIT, 0 stars, 3 commits, so very new. — [GitHub](https://github.com/KanonZombie/emulator-mcp)
- **emucap** (mcpads/emucap). Two MCP servers. "Control" covers screenshots, button press/hold, speed, checkpoints, input replay, memory and register reads, breakpoints and instruction stepping. "Tracking" (optional) records runs and findings. Its Mesen2 adapter covers NES, SNES, SMS, GG, GB/GBC and GBA, and it has adapters for Mednafen, Dolphin, PCSX2, PPSSPP, MAME and others. Windows x86-64 core packages are on GitHub Releases. GPL-2.0-or-later, 35 stars, 240 commits, "stable 1.x". — [GitHub](https://github.com/mcpads/emucap)
  - Mesen2 setup: install the app, then allow network access for the Script window once. The adapter Lua ships in the repo, so nothing needs building. Register with `claude mcp add emucap-control ...`. — [search summary of emucap](https://github.com/mcpads/emucap)
- **mesen-for-ai** (paulomanrique/mesen-for-ai). MCP over stdio. It launches an existing Mesen/MesenCE binary in `--testrunner` mode with a Lua bridge. Tools: `session.load_rom/info/reset/shutdown`, `run.step_frames`, `run.status`, `input.set/get`, `video.export_frame`, `cpu.registers`, `cpu.read_memory`, `cpu.write_memory`, `console.state`, `watch.*`, `breakpoint.*`, `trace.start/stop/list`, `cdl.start/stop/get/export` (CDL covers SNES PRG/CHR). Supports SNES, NES, PCE/PCE-CD and GBA. — [GitHub](https://github.com/paulomanrique/mesen-for-ai)
  - Requirements: Python 3.11+, `MESEN_BIN` env var, and a Mesen build with testrunner and Lua socket support. It uses `xvfb-run` on Linux, and Windows is not mentioned. Run with `PYTHONPATH=src python3 -m mesen_mcp.daemon`. GPL-3.0-only, 3 stars, 21 commits. — [GitHub](https://github.com/paulomanrique/mesen-for-ai)
- **mesen-agent** (atonamy/mesen-agent). Not an MCP server. It is a headless, windowless Mesen2 (~2.1.1) fork, built as a CLI for AI agents: frame-based runs with input schedules, memory read/dump/write, state JSON, save states, breakpoints, stepping, disassembly, call stack, traces, CDL, sandboxed Lua, PNG/AVI/GIF/WAV capture, and JSON Lines output with documented exit codes. Ships an agent skill (`npx skills add atonamy/mesen-agent`). SNES memory types `SnesWorkRam`, `SnesPrgRom`, etc. **Windows x64** zip and PowerShell installer. GPL-3.0-or-later, 3 stars. Mainly NES-focused. — [GitHub](https://github.com/atonamy/mesen-agent)
- **ghidra-bizhawk-mcp** (getanirao). Pairs Ghidra static analysis with BizHawk live emulation. It parses the SNES header and binds Ghidra language `65816:LE:24`. Installs via `pip install ghidra-bizhawk-mcp` or Docker (JDK 17 + Ghidra 11.2), with `MOCK_MODE=1`. Seen only on a Glama listing. I did not verify the repo, license or activity. — [Glama](https://glama.ai/mcp/servers/getanirao/ghidra-bizhawk-mcp)
- **mcp-snes** (thomasjvu/mcp-snes). An SNES emulator over MCP built on SnesJs (a JavaScript core, not snes9x), with a web UI on localhost:3003. Aimed at playing, not debugging. Seen only via a mirror. — [mirror](https://github.kxpsado.workers.dev/thomasjvu/mcp-snes)

**Other systems (patterns worth copying)**

- **dmang-dev family** (all MIT, npm, stdio). `mcp-mgba` uses TCP 8765 with newline-delimited JSON to a Lua bridge in the mGBA frame callback. `mcp-retroarch` sends text commands over UDP 55355 using RetroArch's Network Control Interface (`READ_CORE_MEMORY`, `READ_CORE_RAM`, pause, frame-advance, screenshot, but no gamepad input). `mcp-pine` targets PCSX2 via PINE IPC (memory and state only). — [author write-up](https://cdn.jsdelivr.net/npm/mcp-mgba@0.3.3/docs/BLOG-POST-DRAFT.md); repos [mcp-mgba](https://github.com/dmang-dev/mcp-mgba), [mcp-retroarch](https://github.com/dmang-dev/mcp-retroarch), [mcp-pine](https://github.com/dmang-dev/mcp-pine)
  - RetroArch implication: mcp-retroarch can drive RetroArch's snes9x/bsnes cores for memory reads and frame-advance, but not for controller input. — [write-up](https://cdn.jsdelivr.net/npm/mcp-mgba@0.3.3/docs/BLOG-POST-DRAFT.md)
- **mgba-live-mcp** (PyPI, run via `uvx`). Keeps one persistent mGBA process across tool calls for input, Lua, memory, OAM dumps and screenshots. — [PyPI](https://pypi.org/project/mgba-live-mcp/)
- **PyBoy servers**: `ssimonitch/mcp-pyboy` (under active development; load_rom, press_button, send_input_sequence, capture_screen; license unclear) — [Glama](https://glama.ai/mcp/servers/@ssimonitch/mcp-pyboy/inspect); `mario-andreschak/mcp-gameboy` (serverboy) — [mcpservers.org](https://mcpservers.org/servers/mario-andreschak/mcp-gameboy); tamago1tech Pokemon x Claude (PyBoy in a separate process, reached over TCP) — [site](https://tamago1tech.github.io/pokemon-ai-play/index_en.html); `jmurth1234/ClaudePlayer` (standalone agent, not MCP) — [GitHub](https://github.com/jmurth1234/ClaudePlayer).
- **drhelius Gear\* emulators** (Gearboy, Gearsystem, Geargrafx) embed MCP servers and ship ROM-hacking agent skills. — [Gearboy skill](https://raw.githubusercontent.com/drhelius/Gearboy/master/skills/gearboy-romhacking/SKILL.md); [Geargrafx](https://github.com/drhelius/Geargrafx)
- Others seen: `vice-mcp` (C64) — [GitHub](https://github.com/simen/vice-mcp); `mcp-openmsx` — [unpkg](https://unpkg.com/@nataliapc/mcp-openmsx@1.2.13/README.md); RetroTAS (NES) — [LobeHub](https://lobehub.com/mcp/zevatov-retrotas); `hma-mcp` (GBA Pokemon ROM editing) — [Claude Marketplaces](https://claudemarketplaces.com/mcp/dewayneku/hma-mcp).

### Inferences
- snes9x 1.60, the version bundled in this repo, has no Lua or socket scripting interface that any MCP server targets. Driving it would mean window automation. The practical choices are to switch the debugging emulator to Mesen2/MesenCE (best SNES debugger), BizHawk (bsnes core, mature Lua), or romdev's WASM snes9x core.
- For a quick start on Windows: romdev covers build (asar), run, memory and disassembly in one MCP server. mcp-bizhawk is the most proven SNES live-memory bridge. emucap or mesen-agent fit when you want Mesen2's debugger (breakpoints, CDL, traces).
- Most of these projects have under 60 stars and few commits. Expect rough edges and pin versions.

### Gaps
- Last-commit dates were not visible for most repos.
- The GBAtemp thread "AI+MCP Server for Romhacking and Reverse Engineering" returned 403, so I couldn't identify its server.
- I found no MCP server for standalone snes9x.
- I didn't confirm whether emucap's Mesen2 adapter uses Lua sockets or another IPC.

## Q2. Which MCP servers exist for disassembly and reverse engineering (GhidraMCP, radare2, IDA), and is there 65816 support?

### Takeaway
GhidraMCP (LaurieWired) is the mature, widely used choice. IDA Pro MCP and radare2-mcp also exist. 65816 support is the weak link. Ghidra's 65816 module (achan1989) is unmaintained and has no SNES loader. IDA 9.1 lists SNES/65816 natively but is commercial. For SNES work, a 65816-aware tracing disassembler (DiztinGUIsh, or Mesen2's CDL plus disassembly) is often more practical than Ghidra.

### Cited Findings
- **GhidraMCP** (LaurieWired/GhidraMCP): Apache-2.0, about **12.3k stars**, ~1.4k forks, 64 commits, 56 open issues. It is a Ghidra plugin (HTTP server) plus a Python MCP bridge. Features: decompile, auto-rename methods and data, list methods, classes, imports and exports. Install: Ghidra 12.1.4. Add the zip via File > Install Extensions, enable GhidraMCPPlugin under Configure > Developer, then configure the client (`uvx --from git+https://github.com/LaurieWired/GhidraMCP ghidra-mcp --ghidra-server http://127.0.0.1:8080/`). A headless PyGhidra mode exists. — [GitHub](https://github.com/LaurieWired/GhidraMCP)
- Alternative Ghidra MCP forks and servers: themixednuts/GhidraMCP, bethington/ghidra-mcp, clearbluejar/pyghidra-mcp (headless), 13bm/GhidraMCP. — [search results](https://github.com/themixednuts/GhidraMCP); [pyghidra-mcp](https://pypi.org/p/pyghidra-mcp)
- **radare2-mcp** (radareorg/radare2-mcp, `r2mcp`): written in C on native r2 APIs. Offers HTTP mode (`-H [addr:]port`), a read-only mode, a sandbox lock, and tool restriction. Star counts disagree across aggregators (268 vs 361). — [README](https://cdn.jsdelivr.net/gh/radareorg/radare2-mcp@main/README.md); [Enterprise DNA](https://enterprisedna.co/directories/mcp/radareorg-r2mcp)
- **IDA Pro MCP** (mrexodia/ida-pro-mcp): decompilation and disassembly over MCP. One comparison page cites ~13.5k stars (unverified). — [comparison](https://enterprisedna.co/directories/vs/mrexodia-ida-pro-mcp-vs-radareorg-r2mcp); fork [JordanRO2/MCP-IDA-PRO](https://www.github.com/JordanRO2/MCP-IDA-PRO)
- **65816 in Ghidra:** the achan1989/ghidra-65816 module is "no longer maintained", was tested only on raw binaries, and needs manual setting of the M/X processor-mode flags. — [mirror](https://github.imc.re/achan1989/ghidra-65816). I found no Ghidra SNES cartridge loader. The SNES loader that exists is for IDA 6.x. — [gocha/ida-snes-ldr](https://github.com/gocha/ida-snes-ldr)
- **IDA 9.1** lists "Nintendo Super Entertainment System (SNES) (65816, 65C816)" among its supported processors. — [Hex-Rays docs](https://docs.hex-rays.com/9.1/user-guide/disassembler/supported-processors)
- romdev bundles decompilation via Rizin and Ghidra, but I didn't verify how well it handles 65816. — [GitHub](https://github.com/monteslu/romdev)
- Other 65816 disassemblers usable as CLI tools behind a custom MCP tool: DiztinGUIsh (a tracing SNES disassembler) — [GitHub](https://github.com/patrickmollohan/DiztinGUIsh); 6502bench SourceGen (supports 65816) — [GitHub](https://www.github.com/fadden/6502bench); andlabs/65816disasm — [GitHub](https://github.com/andlabs/65816disasm); npm `snes-disassembler` (claims "MCP server insights", unverified) — [unpkg](https://app.unpkg.com/snes-disassembler@1.0.1/files/README.md).

### Inferences
- 65816 code depends on runtime M/X flag state, so static disassembly goes wrong without traces. Emulator-side CDL and trace logs (Mesen2, exposed by mesen-for-ai and mesen-agent) are the more reliable source for an agent than Ghidra autoanalysis.
- GhidraMCP still helps for annotation and renaming once code regions are known.

### Gaps
- I found no MCP server built specifically around a 65816 disassembler.
- I didn't verify ghidra-bizhawk-mcp's 65816 claims.

## Q3. How hard is it to build a small custom MCP server wrapping asar and a headless emulator, and what should it look like?

### Takeaway
It is moderate work: a few hundred lines of Python, plus a Lua bridge of about 100–200 lines. The MCP side is trivial with the official Python SDK, and nearly all the difficulty is in the emulator bridge (sockets, frame timing, input queuing). The cheapest route is to wrap the asar CLI and **mesen-agent** (headless, JSON Lines, Windows build) as subprocess tools. A live Mesen2/BizHawk Lua socket bridge is the richer option.

### Cited Findings
- Official Python SDK: `uv add "mcp[cli]"` or `pip install "mcp[cli]"`, Python 3.11+. The README example now uses `from mcp.server import MCPServer` with `@mcp.tool()` and `@mcp.resource()` decorators. The SDK supports stdio, Streamable HTTP and SSE transports, `uv run mcp dev server.py` opens the MCP Inspector, and `uv run mcp run server.py --transport streamable-http` serves over HTTP. — [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk)
- Claude Code registers servers with `claude mcp add` (HTTP example: `claude mcp add --transport http romdev http://127.0.0.1:7331/mcp`). — [romdev](https://github.com/monteslu/romdev)
- **Lessons from the dmang-dev author (mGBA, PCSX2, RetroArch servers):** — [write-up](https://cdn.jsdelivr.net/npm/mcp-mgba@0.3.3/docs/BLOG-POST-DRAFT.md)
  - Use a 3-layer structure: protocol client (`src/<protocol>.ts`), tool layer (`src/tools.ts`), entry point (`src/index.ts`). Keep the thin protocol client testable without MCP.
  - Rapid button presses overwrote each other within one frame. The fix is a FIFO input queue with explicit hold and release frames.
  - Probe the emulator API at runtime (e.g. metatables) and report capabilities through `get_info`, so the model can pick fallbacks instead of failing silently.
  - Pipelined requests to PCSX2 dropped replies and wedged the connection. The fix is a timeout on every call (10 s) and serial requests.
  - Write recipe cookbooks (`docs/RECIPES.md`) and explicit scope sections for the model.
  - BizHawk's Lua lacks native sockets in the way mGBA has them, hence a bridge design. mcp-bizhawk solves this with an inverted TCP connection: the server listens and the Lua script connects every frame. — [mcp-bizhawk](https://github.com/dmang-dev/mcp-bizhawk)
- **Mesen2 headless/test runner:** `--testRunner` loads a ROM, runs a Lua script and exits with the code from `emu.stop(N)` (−1 on timeout). Usual flags are `--testRunner --enableStdout --doNotSaveSettings --timeout`. Lua file I/O needs `--debug.scriptWindow.allowIoOsAccess=true`. — [search summary citing Mesen docs and skills](https://skillsmp.com/skills/jonathanpeppers-dotnes-github-skills-nes-emu-debug-skill-md)
- Mesen2 Lua API includes `emu.addEventCallback(fn, emu.eventType.endFrame)`, `emu.takeScreenshot()` (returns PNG data), `emu.getState()`/`emu.setState()`, `emu.reset()`, `emu.stop()`, `emu.breakExecution()`, `emu.resume()`, `emu.step(count, stepType, cpuType)`, `emu.rewind()`, `emu.getCdlData()`, `emu.convertAddress()`. — [Mesen2 llms.txt (context7)](https://context7.com/sourmesen/mesen2/llms.txt)
- `emu.read(address, type, signed)` and `emu.addMemoryCallback(callback, callbackType, startAddress, endAddress, cpuType, memoryType)` exist in the 2.0 reference, but the official docs show a shorter signature. Check against your build. — [Mesen docs](https://www.mesen.ca/docs/apireference/callbacks.html); [Mesen-S memory API](https://www.mesen.ca/snes/docs/apireference/memoryaccess.html)
- Lua sockets: Mesen-S documents `require("socket.core")`. For Mesen2, the emucap and mesen-for-ai docs say Lua socket or network access must be enabled (Script window "allow network access"), which implies LuaSocket is available behind a setting. — [Mesen-S API](https://www.mesen.ca/snes/docs/apireference.html); [mesen-for-ai](https://github.com/paulomanrique/mesen-for-ai)
- Upstream SourMesen/Mesen2 is archived. GUI development continues at nesdev-org/MesenCE. — [mesen-agent](https://github.com/atonamy/mesen-agent)
- RetroArch's UDP 55355 interface is an alternative headless-ish bridge (memory, pause, frame advance, screenshot), but it has no input. — [write-up](https://cdn.jsdelivr.net/npm/mcp-mgba@0.3.3/docs/BLOG-POST-DRAFT.md)

### Inferences (architecture sketch; my design, built on the patterns above)
```
Claude Code ──stdio──> romhack_mcp (Python, mcp SDK)
                        ├─ build layer: subprocess asar.exe (patch a COPY of the clean ROM), flips/beat for IPS/BPS
                        ├─ static layer: subprocess DiztinGUIsh/SourceGen export or own 65816 table disassembler; symbol file from asar --symbols=wla
                        └─ emu layer, choose one:
                             A) batch: mesen-agent CLI (one subprocess per run; JSON Lines out)   <- simplest, deterministic
                             B) live: MesenCE/Mesen2 + bridge.lua; Python listens on 127.0.0.1:PORT,
                                Lua connects and polls each endFrame (mcp-bizhawk "inverted" pattern), NDJSON messages
```
- Suggested tools (keep about 12–15, typed, and deterministic):
  - `build_patch(asm_path, out_rom?)` returns asar stdout/stderr, errors with file:line, symbol map, changed byte ranges.
  - `rom_info()` returns header, mapping (LoROM/HiROM), checksum, and size.
  - `load_rom(path, state?)`, `reset()`, `save_state(slot|name)`, `load_state(...)`.
  - `run_frames(n, inputs=[{frame, buttons, hold}])` uses a FIFO input schedule and returns the final frame count.
  - `read_mem(domain, addr, len)` with domains WRAM, SRAM, VRAM, OAM, CGRAM, ROM, given as SNES bus or file offset. Include an `addr_convert(snes<->pc)` helper.
  - `write_mem(domain, addr, bytes)`. Note that this is RAM-only and does not persist.
  - `screenshot()` returns an MCP image (PNG).
  - `set_breakpoint(addr, kind=exec|read|write, domain)` / `set_watchpoint(...)`, `run_until_break(max_frames)`, `cpu_state()` (A/X/Y/S/D/DB/PB/P including the M/X flags), `disassemble(addr, count, use_cdl_flags=True)`, `trace(frames)`.
  - `ram_search_snapshot()` / `ram_search_filter(op)` for memory-search workflows (the Gearboy skill pattern).
  - `cdl_export()` to feed static disassembly.
- Add safeguards: a timeout on every bridge call, one request in flight at a time, a capability probe on connect, never overwriting the clean ROM, and a save state before each experiment.
- Effort estimate (my judgement, not sourced): about a day for build + mesen-agent batch tools, and 2–4 days for a robust live Lua socket bridge with breakpoints and input queueing.
- Before building, try romdev or emucap first. Either may already cover 80% of this surface on Windows.

### Gaps
- I didn't verify the exact Mesen2 CLI flag spelling, the Lua socket setting name, or mesen-agent's CLI syntax against current builds.
- I didn't confirm an MCP SDK Image return-type example from primary docs. The README fetch didn't show one.
- The standalone `fastmcp` package and TypeScript SDK details weren't fetched.

## Q4. What notable AI-driven ROM hacking and RE write-ups exist, and what lessons do they offer?

### Takeaway
Write-ups agree that LLM plus MCP is good at pattern finding (register usage, load/dec/store idioms, RAM search) but slow and overconfident. Tool write access, save-state discipline, and grounding in emulator state rather than screenshots matter most.

### Cited Findings
- **River Raid with Claude + GhidraMCP** (Team Quesma, dev.to). Claude found the lives-decrement code and the fix was `DEY` ($88) to `NOP` ($EA) at offset 0x355. But Claude misidentified the game as Centipede, couldn't rebase the image because the MCP tools lacked write access, and some calls took ~30 s. Setup was fragile, with four failure points. — [dev.to](https://dev.to/teamquesma/reverse-engineering-river-raid-with-claude-ghidra-and-mcp-3oio)
- **dmang-dev "What I learned building MCP servers for mGBA, PCSX2, and RetroArch"**: input queueing, capability probing, timeouts, recipes (details in Q3). — [draft](https://cdn.jsdelivr.net/npm/mcp-mgba@0.3.3/docs/BLOG-POST-DRAFT.md)
- **Gearboy ROM-hacking skill** gives a canonical agent workflow: check the MCP connection first, iterate snapshot/compare RAM search, set a write breakpoint to find the modifying code, save state before every change, watch for BCD scores and custom character maps, verify every change with screenshots, and remember that `write_memory` is not persistent (patch the ROM with an external tool). — [SKILL.md](https://raw.githubusercontent.com/drhelius/Gearboy/master/skills/gearboy-romhacking/SKILL.md)
- Claude Plays Pokemon-style setups that infer state from screenshots are what the newer PyBoy MCP servers avoid by reading RAM directly. — [search summary / Pixel Flippers, mcp-pyboy listings](https://glama.ai/mcp/servers/fek7nmzmb5)
- A guide on setting up mGBA MCP for Claude Plays Pokemon (2026). — [tech-insider](https://tech-insider.org/mgba-mcp-claude-plays-pokemon-setup-2026/)
- **ghidra-plays-mario** (nevesnunes) is an earlier experiment linking Ghidra with emulation for Mario. — [GitHub](https://github.com/nevesnunes/ghidra-plays-mario)
- **snesrecomp** (mstan) is an SNES static recompilation project that appeared in searches about Claude and SNES. — [GitHub](https://github.com/mstan/snesrecomp)

### Inferences
- For this SMB SNES project: run RAM search and write breakpoints in the emulator, then make the persistent change as asar source (not a hex edit), rebuild, and verify by screenshot and memory read. Each step should be an MCP tool, so the agent never has to edit binaries by hand.
- Give the agent a symbol/RAM map resource (e.g. SMW Central or Data Crystal RAM maps) to cut down on confident misidentification.

### Gaps
- I found no published write-up of an end-to-end AI-driven SNES (65816) ROM hack using MCP. The SNES examples are tools, not case studies.
- The GBAtemp community thread was inaccessible (403).
