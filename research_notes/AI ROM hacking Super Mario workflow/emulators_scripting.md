# SNES emulators with scripting/debug APIs an AI agent can drive headlessly (Windows 11, Dec 2026)

Scope: which emulator best lets an agent load a ROM, run N frames, read/write memory, set breakpoints/watchpoints, trace execution, take screenshots and inject input from the command line. Research done 2026-12-14. Items marked "(unverified, from prior knowledge)" were not confirmed against a fetched primary source in this session. The report writer should present them as needing a check, not as fact.

## Which emulator best supports agent-driven, scripted debugging? (Mesen2 / MesenCE / mesen-agent, BizHawk, snes9x, bsnes-plus, ares, RetroArch)

### Takeaway
The Mesen family is the strongest option. Mesen2 has a full Lua API (memory read/write, memory and exec callbacks, savestates, screenshots, input, CPU state) and a headless `--testRunner` mode that runs at maximum speed and exits through `emu.stop(code)`. Two status changes matter. Upstream Mesen2 was archived on 2026-06-04, and its maintained successor is **MesenCE** (nesdev-org). A community fork, **mesen-agent**, is a windowless CLI built specifically for AI agents, with flags for breakpoints, trace, memory dumps, screenshots and JSON output. **BizHawk** comes second: it has strong Lua and socket/HTTP/memory-mapped-file IPC, but it is a GUI app with no true headless mode. snes9x 1.60 (official) has no Lua. bsnes-plus has a good GUI debugger but no scripting.

### Cited Findings

**Mesen2 (upstream, archived) and MesenCE (maintained successor)**
- Mesen2 repo: "This repository was archived by the owner on Jun 4, 2026. It is now read-only." It reflects Mesen "as it was around version 2.1.1 in mid-2025" and points to MesenCE for the latest version. — [SourMesen/Mesen2](https://github.com/SourMesen/Mesen2)
- Mesen2 Windows 10/11 "native" builds need no .NET. The Windows 7/8 build needs .NET 6, and other .NET builds need .NET 8. — [SourMesen/Mesen2](https://github.com/SourMesen/Mesen2)
- MesenCE is a community-managed fork of Mesen2 under the nesdev-org GitHub org. It supports NES, SNES, GB/SGB/GBC, GBA, PC Engine, SMS/GG and WonderSwan. Its Windows dev build targets .NET 10 with AoT. — [nesdev-org/MesenCE](https://github.com/nesdev-org/MesenCE)
- MesenCE released Mesen 2.2.0 on 04 Jun and 2.2.1 (iNES hotfix) on 05 Jun, presumably 2026, the same week as the upstream archive. The year is not shown on the page. 2.2.0 has about 150 changes. The SNES items are an SPC dumper, MSU-1 fixes, better offset-per-tile accuracy, Turbo File Twin and NTT Data Keypad. The highlights do not mention changes to Lua, the test runner or the CLI. — [MesenCE releases](https://github.com/nesdev-org/MesenCE/releases)
- **Verified CLI switches** (Mesen2 `UI/Utilities/CommandLineHelper.cs`). Matching is case-insensitive, and the prefix can be `-`, `--` or `/`.
  - `--novideo`, `--noaudio`, `--noinput`, `--fullscreen`
  - `--enableStdout`, `--doNotSaveSettings`, `--loadLastSession`
  - `--recordMovie=<file>`
  - `--timeout=<n>` sets TestRunnerTimeout, default 100. The unit is not stated in the parser; probably seconds.
  - Any existing `*.lua` file argument is loaded as a script. Any other existing file is loaded as a ROM.
  - `--testRunner` is detected separately (`IsTestRunner`).
  - Unknown switches are passed to `ConfigManager.ProcessSwitch`, which can set config values.
  — [CommandLineHelper.cs](https://github.com/SourMesen/Mesen2/blob/master/UI/Utilities/CommandLineHelper.cs)
- Test runner usage per the Mesen docs: `Mesen.exe --testrunner MyGame.nes MyTest.lua`. Mesen starts headless and runs at maximum speed until the script calls `emu.stop()`. The exit code reports whether the test passed or failed. — [Mesen API reference](https://www.mesen.ca/docs/apireference.html). Note: that docs site is mostly the original Mesen (NES) documentation. Its pages describe NES memory types (prgRom/chrRom).
- Mesen2 commit "Debugger: Lua - Keep the first non-zero value when emu.stop + prevent crash when called multiple times" (April 2024). — [commit 852f92f](https://www.github.com/SourMesen/Mesen2/commit/852f92fd311482057cd93878574c5d6bfd5a094d)
- **Mesen2 Lua functions registered in `Core/Debugger/LuaApi.cpp`:**
  - Memory: `getMemorySize`, `read`, `write`, `read16`, `write16`, `read32`, `write32`, `readWord`, `writeWord`, `convertAddress`, `getLabelAddress`
  - Callbacks: `addMemoryCallback`, `removeMemoryCallback`, `addEventCallback`, `removeEventCallback`
  - Screen: `drawString`/`drawPixel`/`drawLine`/`drawRectangle`/`clearScreen`, `getScreenSize`, `getScreenBuffer`, `setScreenBuffer`, `getPixel`, `takeScreenshot`
  - Input: `getInput`, `setInput`, `isKeyPressed`, `getMouseState`
  - Logging: `log`, `displayMessage`, `getLogWindowLog`
  - Execution control: `reset`, `stop`, `breakExecution`, `resume`, `step`, `rewind`
  - Savestates and CPU state: `createSavestate`, `loadSavestate`, `getState`, `setState`
  - Access counters and CDL: `getAccessCounters`, `resetAccessCounters`, `getCdlData`
  - Cheats: `addCheat`, `clearCheats`
  - Other: `getScriptDataFolder`, `getRomInfo`
  - Enums: `memType`, `callbackType`, `cpuType`, `eventType`, `stepType`, `counterType` (`readCount`, `writeCount`, `execCount`, `lastReadClock`, `lastWriteClock`, `lastExecClock`)
  — [LuaApi.cpp](https://github.com/SourMesen/Mesen2/blob/master/Core/Debugger/LuaApi.cpp)
- `memType` names are the C++ `MemoryType` names with the first letter lowercased, plus `...Debug` variants that read without side effects. The SNES values are `SnesMemory`, `SnesPrgRom`, `SnesWorkRam`, `SnesSaveRam`, `SnesVideoRam`, `SnesSpriteRam`, `SnesCgRam`, `SnesRegister`, plus `SpcRam`, `SpcMemory`, `Sa1*`, `Gsu*` and others. In Lua these become `emu.memType.snesWorkRam`, `emu.memType.snesVideoRam` and so on. — [MemoryType.h](https://raw.githubusercontent.com/SourMesen/Mesen2/master/Core/Shared/MemoryType.h); naming rule from [LuaApi.cpp](https://github.com/SourMesen/Mesen2/blob/master/Core/Debugger/LuaApi.cpp)
- Memory callback semantics (Mesen docs): read callbacks run after the read, and write callbacks run before the write. If the callback returns an integer, it replaces the value being read or written. — [Mesen callbacks docs](https://www.mesen.ca/docs/apireference/callbacks.html)

**mesen-agent (community fork for AI agents)**
- It is "a native, windowless emulator, debugger, and evidence-capture toolkit" for AI coding agents, forked from Mesen 2.1.1. It is a CLI over a narrow agent ABI in MesenCore and emits JSON Lines. Consoles: NES, SNES, GB/GBC, GBA, PCE, SMS/GG, WonderSwan. — [atonamy/mesen-agent](https://github.com/atonamy/mesen-agent)
- Flags (from the README examples):
  - Run control: `--frames`, `--timeout`, `--home`, `--no-max-speed`, `--input` (an input schedule)
  - Inspection: `--list-memory`, `--pc`, `--read-memory`, `--dump-memory`, `--disassemble`, `--callstack`
  - Debugging: `--breakpoint`, `--step`, `--trace`, `--save-cdl`
  - Output: `--state-json`, `--screenshot`, `--video`, `--audio`, `--save-state`
  - Lua: `--lua`, `--lua-allow-io`, `--lua-allow-network`, `--lua-timeout`
  — [mesen-agent](https://github.com/atonamy/mesen-agent)
- Exit codes: 0 ok; the script's own `emu.stop(code)`; 2 bad args; 3 ROM/runtime/artifact failure; 4 wall-clock timeout; 5 Lua failure. The README advises treating a run as successful only when `summary.ok` is true and `lua_log.error_count` is 0, not from the exit code alone. Lua IO and network are off by default. On Windows it is built with MSBuild and VS2022, so there may be no prebuilt binary. — [mesen-agent](https://github.com/atonamy/mesen-agent)

**BizHawk**
- **Verified EmuHawk CLI options:**
  - Positional `rom`, given last
  - `--lua <file>` (implies `--luaconsole`)
  - `--load-state <path>`, `--load-slot <n>`, `--movie <path>`, `--config <path>`
  - `--chromeless`, which "never shows the GUI". This is not headless: the window still exists.
  - `--dump-type` + `--dump-name`, `--dump-length <frame>`, `--dump-frames <list>`, `--dump-close` (quit after the A/V dump)
  - IPC: `--socket-ip`/`--socket-port` (with `--socket-udp`), `--url-get`/`--url-post` (HTTP), `--mmf <path>` (memory-mapped file)
  - Other: `--open-ext-tool-dll`, `--userdata key:value;...`, `--version`
  — [BizHawk ArgParser.cs](https://github.com/TASEmulators/BizHawk/blob/master/src/BizHawk.Client.Common/ArgParser.cs)
- `--help` support arrived on Windows in 2.11.1 (dev build). The TASVideos page does not mention a headless mode. — [TASVideos BizHawk CommandLine](https://tasvideos.org/Bizhawk/CommandLine)
- Lua function reference — [TASVideos BizHawk LuaFunctions](https://tasvideos.org/BizHawk/LuaFunctions). (Unverified, from prior knowledge) relevant functions:
  - `emu.frameadvance()`
  - `memory.read_u8`/`memory.write_u8` with domains such as "WRAM", "VRAM", "CARTROM"
  - `event.onmemorywrite`/`onmemoryexecute`
  - `joypad.set`, `client.screenshot(path)`, `client.exit()`
  - `savestate.load`
  - `comm.socketServerSend`/`comm.httpGet` for IPC

**snes9x**
- Lua exists in **snes9x-rr** (the TASEmulators fork), not in the official snes9x 1.60 that the user has. Examples: `memory.registerwrite(address, [size,] [cpuname,] func)` and `emu.frameadvance()`. Older docs use `snes9x.frameadvance()`. `emu.frameadvance` cannot be called from a coroutine or a registered callback. — [snes9x-rr Lua wiki mirror](https://github-wiki-see.page/m/TASEmulators/snes9x-rr/wiki/Lua-Functions); [TASVideos Snes9x Lua](https://tasvideos.org/EmulatorResources/Snes9x/LuaFunctions)

**bsnes-plus**
- Its debugger has register editing, a memory editor with breakpoints over the full address space, live code/data highlighting, VRAM/sprite/tilemap viewers, and SA-1/SuperFX debugging. The page mentions no scripting or CLI automation. Win64 dev builds come in compatibility and accuracy profiles from AppVeyor. — [devinacker/bsnes-plus](https://github.com/devinacker/bsnes-plus)

**ares**
- ares has a GDB server, but every source found uses it for N64 (libdragon). The v141 notes mention GDB multi-byte writes and RDRAM writes, which are N64-specific. No source confirmed SNES GDB support. — [libdragon wiki: Debugging via gdb](https://github-wiki-see.page/m/DragonMinded/libdragon/wiki/Debugging-via-gdb); [ares v141 notes](https://ares-emu.net/news/ares-v141-released)

**RetroArch / libretro**
- It has a UDP Network Control Interface on default port 55355, enabled with `network_cmd_enable = "true"` / `network_cmd_port`. Commands include `READ_CORE_MEMORY`, `WRITE_CORE_MEMORY`, `READ_CORE_RAM`, `WRITE_CORE_RAM`, `GET_STATUS`, `PAUSE_TOGGLE`, `FRAMEADVANCE`, `SCREENSHOT`, `LOAD_STATE_SLOT`, `SAVE_FILES`/`LOAD_FILES`, `LOAD_CORE`. Commands can also be sent with the `--command` CLI flag. — [libretro Network Control Interface](https://docs.libretro.com/development/retroarch/network-control-interface/)

### Inferences
- **Ranking for an agent on Windows:**
  1. **MesenCE** with Lua plus `--testRunner`. It is maintained, has a native Windows build, and its in-process Lua gets exec/read/write callbacks, CPU state, screenshots, input and savestates.
  2. **mesen-agent**, if it builds on Windows. It is purpose-built, and its `--trace`, `--breakpoint`, `--dump-memory` and `--screenshot` flags with JSON output remove the need to write Lua for common tasks. It is a young single-maintainer fork, so check activity before relying on it.
  3. **BizHawk**, when a persistent, stateful TCP/HTTP session is wanted rather than one-shot runs. Its socket/HTTP/MMF IPC is built in. It shows a window and is heavier.
  4. **RetroArch NCI**, as a lightweight external-control fallback with memory peek/poke, frame advance and screenshot. It has no breakpoints or trace.
  5. snes9x-rr and bsnes-plus are of little use for automation. bsnes-plus stays useful for manual GUI inspection.
- Test runner flags survive the move from Mesen2 to MesenCE only if MesenCE kept `CommandLineHelper.cs`. Since MesenCE is a direct fork, it very likely did, but this should be tested.
- Moving from manual snes9x 1.60 debugging to Mesen Lua turns "set a breakpoint, step, read memory by hand" into one scripted run that logs every write to a RAM address along with the PC. That should be the main speed-up for this user.
- Trace logging: Mesen2 has a GUI trace logger. The registered Lua function list has no trace-logger function, so tracing from Lua means an exec callback that logs PC and registers via `emu.getState()`, which is slow but workable. mesen-agent exposes `--trace` directly.

### Gaps
- No Mesen2-specific Lua docs page was fetched. mesen.ca/docs reflects the NES-era Mesen, and Mesen2 ships its API docs inside the app's script window. The exact Mesen2 signatures for `addMemoryCallback` (believed `callback, callbackType, start, end, cpuType, memType`), `setInput(input, port)`, `takeScreenshot()` (believed to return PNG bytes as a string) and the `eventType` members (believed `startFrame`, `endFrame`, `inputPolled`, `codeBreak`, `reset`, `nmi`, `irq`, `stateLoaded`, `stateSaved`, `scriptEnded`) are unverified.
- Whether Lua `io` is available by default in Mesen2/MesenCE, which is needed to write dump files, was not verified. Mesen has a "allow access to I/O/OS functions" script setting (unverified).
- The unit of `--timeout` (probably seconds) and whether `--testRunner` suppresses the window entirely in MesenCE were not verified.
- No `--help`-style list of MesenCE flags or MesenCE docs site was found.
- Whether mesen-agent publishes Windows binaries is unknown.
- ares SNES debugger/GDB support is unconfirmed.

## Which support fully non-interactive runs (run N frames, dump RAM/VRAM, screenshot, exit)? Any socket/HTTP/TCP control APIs?

### Takeaway
Fully non-interactive, exit-on-completion runs are documented for Mesen2/MesenCE (`--testRunner` + Lua `emu.stop(code)`), mesen-agent (`--frames`, `--dump-memory`, `--screenshot`, JSON summary) and BizHawk (`--lua` script calling `client.exit()`, or `--dump-close`, but always with a window). Built-in network control exists in BizHawk (TCP/UDP socket, HTTP GET/POST, memory-mapped file) and RetroArch (UDP 55355). Mesen offers only LuaSocket from inside scripts.

### Cited Findings
- Mesen `--testrunner` runs headless at maximum speed until `emu.stop()`. The process exit code is the value passed in. — [Mesen API reference](https://www.mesen.ca/docs/apireference.html)
- Mesen2 `--timeout=<n>` is the test runner timeout, default 100. — [CommandLineHelper.cs](https://github.com/SourMesen/Mesen2/blob/master/UI/Utilities/CommandLineHelper.cs)
- A third-party agent skill page reports the process returns -1 if `--timeout` expires first, and shows `emu.stop(0)` called from an endFrame callback. This is a secondary source. — [skillsmp nes-emu-debug skill](https://skillsmp.com/skills/jonathanpeppers-dotnes-github-skills-nes-emu-debug-skill-md)
- The Mesen docs' API page includes a LuaSocket sample, so a script can open sockets itself. mesen-agent gates this behind `--lua-allow-network`. Neither has a built-in control server. — [Mesen API reference](https://www.mesen.ca/docs/apireference.html); [mesen-agent](https://github.com/atonamy/mesen-agent)
- mesen-agent needs no window, display server, host audio device or physical input backend. — [mesen-agent](https://github.com/atonamy/mesen-agent)
- BizHawk IPC: `--socket-ip`/`--socket-port`/`--socket-udp`, `--url-get`/`--url-post`, `--mmf`. `--chromeless` hides the GUI chrome. `--dump-close` quits after the A/V dump. — [BizHawk ArgParser.cs](https://github.com/TASEmulators/BizHawk/blob/master/src/BizHawk.Client.Common/ArgParser.cs)
- RetroArch NCI is UDP on port 55355 and supports `READ_CORE_MEMORY`/`WRITE_CORE_MEMORY`/`FRAMEADVANCE`/`SCREENSHOT`/`PAUSE_TOGGLE`/`LOAD_STATE_SLOT`. — [libretro NCI docs](https://docs.libretro.com/development/retroarch/network-control-interface/)

### Inferences
- **Recommended agent loop:** the agent writes a Lua script and runs `Mesen.exe --testRunner --timeout=60 rom.sfc script.lua`. The script writes RAM/VRAM dumps, a PNG and a log into the script data folder and calls `emu.stop(0)`. The agent then reads the files. Each run is stateless and reproducible; load a savestate at start to skip to the level of interest.
- For interactive back-and-forth (poke, step, look), BizHawk's socket IPC or RetroArch NCI keep an emulator session alive between agent commands. A Mesen script could do the same with LuaSocket, but you would build that yourself.

### Gaps
- No primary-source confirmation that BizHawk's `client.exit()` produces a clean exit code usable by the agent.
- Whether the RetroArch `SCREENSHOT` command saves to a predictable path in headless mode was not checked.

## Accuracy considerations for Super Mario All-Stars

### Takeaway
SMAS is a standard cartridge with no enhancement chip, so every modern emulator here (Mesen2/MesenCE, bsnes/higan/ares, snes9x, BizHawk's bsnes/Snes9x cores) runs it fine. Accuracy matters less than tooling. Use the same emulator for scripted verification and final play-testing, and confirm on a cycle-accurate core (Mesen or bsnes/ares) before trusting timing-sensitive edits.

### Cited Findings
- Mesen2/MesenCE support the SNES and its enhancement chips (SA-1, GSU, CX4, ST018, DSP...), per the memory types exposed. — [MemoryType.h](https://raw.githubusercontent.com/SourMesen/Mesen2/master/Core/Shared/MemoryType.h)
- MesenCE 2.2.0 improved SNES offset-per-tile accuracy and MSU-1. — [MesenCE releases](https://github.com/nesdev-org/MesenCE/releases)
- The ares SNES core is described as particularly complete and polished. — [ares (GameTechWiki)](https://emulation.gametechwiki.com/index.php/Ares)
- bsnes-plus offers accuracy and compatibility build profiles. — [devinacker/bsnes-plus](https://github.com/devinacker/bsnes-plus)

### Inferences
- The user's snes9x 1.60 is less accurate than Mesen/bsnes. Edits that depend on exact timing (raster effects, IRQ timing, DMA during HDMA) could behave differently on hardware. For typical SMAS graphics, text and level edits this is unlikely to matter.

### Gaps
- No SMAS-specific emulator compatibility report or known-issue list was found.
- That SMAS uses no enhancement chip is from prior knowledge, not a fetched source.

## Concrete minimal example scripts/commands for the best 1-2 options

### Takeaway
Below are a MesenCE/Mesen2 test-runner pattern and a BizHawk pattern. The CLI flags are verified from source. The Lua bodies use function names verified in `LuaApi.cpp`, but their exact argument orders are partly unverified (see Gaps), so the writer should label them "verify against the in-app API reference".

### Cited Findings
- Verified pieces:
  - Mesen `--testRunner`, `--timeout=`, `*.lua` positional, `emu.stop(exitCode)` — [CommandLineHelper.cs](https://github.com/SourMesen/Mesen2/blob/master/UI/Utilities/CommandLineHelper.cs); [Mesen API reference](https://www.mesen.ca/docs/apireference.html)
  - Lua names `read`, `write`, `addMemoryCallback`, `addEventCallback`, `takeScreenshot`, `getScreenBuffer`, `setInput`, `getState`, `loadSavestate`, `log`, `getScriptDataFolder` — [LuaApi.cpp](https://github.com/SourMesen/Mesen2/blob/master/Core/Debugger/LuaApi.cpp)
  - `memType` SNES names — [MemoryType.h](https://raw.githubusercontent.com/SourMesen/Mesen2/master/Core/Shared/MemoryType.h)
  - BizHawk flags — [ArgParser.cs](https://github.com/TASEmulators/BizHawk/blob/master/src/BizHawk.Client.Common/ArgParser.cs)

**Mesen (MesenCE / Mesen2) — run 600 frames, log writes to a WRAM address with the PC, dump WRAM/VRAM, screenshot, exit**
```
Mesen.exe --testRunner --timeout=60 "SMAS.sfc" "probe.lua"
echo %ERRORLEVEL%
```
```lua
-- probe.lua (arg orders after the first two params are unverified; check Mesen's in-app Lua help)
local dir = emu.getScriptDataFolder()
local frames, TARGET = 0, 600
local logf = io.open(dir .. "/writes.log", "w")   -- may require enabling I/O access in script settings

-- watchpoint: CPU writes to $7E0754 (example WRAM address)
emu.addMemoryCallback(function(addr, value)
  local s = emu.getState()
  logf:write(string.format("f=%d pc=%06X addr=%06X val=%02X\n", frames, s["cpu.pc"] or 0, addr, value))
end, emu.callbackType.write, 0x7E0754, 0x7E0754)

emu.addEventCallback(function()
  frames = frames + 1
  if frames == 300 then emu.setInput({start = true}, 0) end -- inject input (signature unverified)
  if frames >= TARGET then
    local function dump(mt, name)
      local f = io.open(dir .. "/" .. name, "wb")
      for i = 0, emu.getMemorySize(mt) - 1 do f:write(string.char(emu.read(i, mt))) end
      f:close()
    end
    dump(emu.memType.snesWorkRam,  "wram.bin")
    dump(emu.memType.snesVideoRam, "vram.bin")
    local png = io.open(dir .. "/shot.png", "wb"); png:write(emu.takeScreenshot()); png:close()
    logf:close()
    emu.stop(0)
  end
end, emu.eventType.endFrame)
```

**BizHawk — scripted run with exit (window visible, `--chromeless` to hide chrome)**
```
EmuHawk.exe --chromeless --lua=probe_bh.lua "SMAS.sfc"
```
```lua
-- probe_bh.lua (function names from TASVideos BizHawk Lua reference; unverified this session)
event.onmemorywrite(function(addr, val) console.log(string.format("%X <- %X pc=%X", addr, val, emu.getregister("PC"))) end, 0x7E0754)
for i = 1, 600 do
  if i == 300 then joypad.set({Start = true}, 1) end
  emu.frameadvance()
end
client.screenshot("shot.png")
client.exit()
```
For a persistent session, add `--socket-ip=127.0.0.1 --socket-port=9999` and use `comm.socketServerSend`/`comm.socketServerResponse` in Lua. — [ArgParser.cs](https://github.com/TASEmulators/BizHawk/blob/master/src/BizHawk.Client.Common/ArgParser.cs)

**RetroArch NCI one-liner (memory peek, UDP 55355)**
```
retroarch.exe -L snes9x_libretro.dll SMAS.sfc   # with network_cmd_enable = "true"
retroarch.exe --command "READ_CORE_MEMORY 7E0754 16"
```
— [libretro NCI docs](https://docs.libretro.com/development/retroarch/network-control-interface/)

### Inferences
- An agent should first run a "hello" script (`emu.log` + `emu.stop(0)`) to confirm the test runner exits cleanly and to find where `getScriptDataFolder()` points. It should then grow the probe from there.
- A savestate made once in the GUI at the point of interest (`emu.loadSavestate` at frame 1) removes boot and menu navigation from every run.

### Gaps
- The `emu.getState()` key name for the SNES PC (shown as `"cpu.pc"`) is a guess. Its real key names should be checked by dumping the table once.
- `emu.setInput` argument order and button key names for SNES are unverified.
- BizHawk `event.onmemorywrite` domain/scope arguments for SNES and the `emu.getregister("PC")` register name are unverified.
- The `READ_CORE_MEMORY` address-space mapping for the snes9x core is unverified.
