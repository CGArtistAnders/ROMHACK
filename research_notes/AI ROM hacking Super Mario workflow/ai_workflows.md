# AI/LLM-Assisted ROM Hacking Workflows for SMAS SMB1 (65816 SNES)

Scope note: about 15 searches and fetches, done 2026-12-14. Several official doc pages (the Mesen2 Lua enum/memory pages and the asar manual chapters on directives and CLI) either returned only a table of contents or a 404. Facts I could not verify against a fetched source are in Gaps, or in Inferences marked "background knowledge, unverified."

## 1. Disassembly-first workflow (generating a disassembly, asar output, labeling)

### Takeaway
An agent should not disassemble SMAS from scratch. Maseya's SMAS-Disassembly already covers SMB1, builds with asar, and is set up for VS Code. The doppelganger NES SMBDIS.ASM is the semantic reference for labels. DiztinGUIsh, fed with emulator traces, is the main tool for fixing up code/data on top of that. Ghidra support for 65816/SNES is weak and largely unmaintained.

### Cited Findings
- **Maseya/SMAS-Disassembly** is a disassembly and documentation project for the whole SMAS ROM. Its code banks cover the title/select screens, SMB1, The Lost Levels, SMB2 and SMB3. Stats: 127 commits, 37 stars. It builds with **asar** (a Windows asar EXE is bundled in `Assembly/`), through a VS solution or VS Code build tasks, and the emulator path is set in `launch.json` or the `DEFAULT_DEBUG_SNES_EMU_PATH` env var. — [GitHub: Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly)
- Caveats from the same README: the assemblable version "is not perfect", and adding or removing code may break the ROM. The TODO list (dated 2017-02-06) still includes labeling ROM-access opcodes and DMA tables and assigning data sizes. Code is tagged "TODO" (needs review) and "INVALID" (likely unused). The README does not say which ROM revision it targets. It links the NES SMB1/SMB2J disassemblies as documentation. — [GitHub: Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly)
- The ecosyste.ms index records the repo's last push as January 2021. — [ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2FMaseya%2FSMAS-Disassembly)
- In an Oct 2025 NESdev "SMAS Hacking" thread, segaloco asked for a thorough SMAS disassembly comparable to the NES ones. The reply was that nothing better than Maseya's exists. The thread cites code paths such as `Assembly/SMB2J/code/b0D/_b0D.asm`. — [NESdev forum: SMAS Hacking](https://forums.nesdev.org/viewtopic.php?p=305112)
- **NES SMB1 references:** doppelganger's SMBDIS.ASM is the standard fully commented disassembly ([gist 1wErt3r/4048722](https://gist.github.com/1wErt3r/4048722)). Derivatives include threecreepio/smb-disassembly (ca65 port, [uithub](https://uithub.com/threecreepio/smb-disassembly)), pgattic/smb1-disasm (byte-identical but more readable), jroweboy/smb1base ("ROM hacking friendly" SMB1, [GitHub](https://github.com/jroweboy/smb1base)) and MitchellSternke/SuperMarioBros-C (a C port, [GitHub](https://github.com/MitchellSternke/SuperMarioBros-C)). — [search summary of these repos](https://awesome.ecosyste.ms/projects/github.com%2Fthreecreepio%2Fsmb-disassembly)
- bonimy/MushROMs includes an SMB1 level-format document that was recommended in the SMAS thread. — [NESdev forum](https://forums.nesdev.org/viewtopic.php?p=305112); [GitHub: bonimy/MushROMs](https://github.com/bonimy/MushROMs)
- **DiztinGUIsh** is a SNES disassembler. You flag each byte as code or data, add labels and comments, and export `.asm` files that asar can reassemble to verify integrity. It imports tracelogs from BizHawk and bsnes, and can capture live from bsnes-plus over a socket. One caveat is that some ROMs need an asar fix for relative branch addressing. — [DiztinGUIsh HELP.md](https://github.com/IsoFrieze/DiztinGUIsh/blob/master/DiztinGUIsh/dist/HELP.md); [Trace capture instructions](https://github.com/IsoFrieze/DiztinGUIsh/blob/master/TRACE%20CAPTURE%20INSTRUCTIONS.md); [bsnes-plus PR #268](https://github.com/devinacker/bsnes-plus/pull/268)
- I found no evidence that DiztinGUIsh imports Mesen traces. — (search returned nothing; see Gaps)
- **Ghidra:** the main SNES loader, achan1989/ghidra-snes-loader, was archived on 2024-03-27, targets Ghidra 9.1+ and builds with Gradle. I found no maintained 65816 processor module. IDA has gocha/ida-snes-ldr plus a 65816 module, for IDA 6.x. andlabs/65816disasm is a standalone SNES disassembler. — [ghidra-snes-loader mirror](https://github.lionck.workers.dev/achan1989/ghidra-snes-loader); [gocha/ida-snes-ldr](https://github.com/gocha/ida-snes-ldr); [andlabs/65816disasm](https://github.com/andlabs/65816disasm)
- Mesen (SNES) can import labels from CA65/CC65, bass and RGBDS. It has an assembler, trace logger, memory access counters, event viewer (NMI/IRQ/register timing) and Lua script window, and can save edits as `.sfc` or `.ips`. — [Mesen SNES debugging docs](https://www.mesen.ca/snes/docs/debugging.html)

### Inferences
- Best agent loop: clone Maseya's disassembly, confirm it reassembles byte-identical to the user's ROM (hash compare), then make all edits as source changes or asar patches. Because the README warns that shifting code breaks things, prefer **hijack + freespace patches** over inline insertions until the disassembly is proven relocatable.
- For any routine in Maseya's SMB1 bank, the agent can match it to the corresponding SMBDIS.ASM routine by structure and RAM addresses (see section 3) and borrow its labels and comments. That turns a weakly labeled SNES disassembly into a well-understood one with no debugger. LLMs are good at this kind of pattern-matching (see section 6).
- Ghidra is a poor fit here, given the archived loader and missing processor module. Text-based asm and grep work better for an agent.

### Gaps
- I did not verify whether Maseya's build reproduces the US 1.0 ROM (CRC32 925637C7) byte-for-byte. Check locally.
- Whether DiztinGUIsh has added Mesen2 trace import by Dec 2026 is unknown.
- I found no maintained tool that produces asar output directly from a Mesen2 CDL file.

## 2. Trace/watch-based discovery, automatable by an agent (Mesen2, BizHawk, headless)

### Takeaway
Mesen2's Lua API (memory read/write/exec callbacks, event callbacks, `emu.stop(exitCode)`) and its headless `--testrunner` mode give a scriptable replacement for clicking through SNES9X's debugger. An agent-oriented Mesen2 fork, **mesen-agent**, adds JSON output, breakpoints, traces, CDL, save states and screenshots from the CLI. This is the most direct fix for the "manual debugger is too slow" problem.

### Cited Findings
- **Mesen Lua memory callbacks:** `emu.addMemoryCallback(function, type, startAddress [, endAddress])` calls the function with `(address, value)` and returns a reference. It fires after reads and before writes, and returning an integer **overrides** the value read or written. `emu.removeMemoryCallback(ref, type, start[, end])` removes it. Event callbacks use `emu.addEventCallback(function, eventType)`. — [Mesen Lua callbacks doc](https://www.mesen.ca/docs/apireference/callbacks.html)
- **Test runner:** `Mesen.exe --testrunner MyGame.sfc MyTest.lua` runs headless at maximum speed until the script calls `emu.stop(code)`, and the process exit code equals that code, which gives pass/fail for CI. LuaSocket (`socket.core`) is available. — [Mesen Lua API reference](https://www.mesen.ca/docs/apireference.html)
- A third-party agent skill documents Mesen2 flags: `--testRunner`, `--enableStdout`, `--timeout` (exit -1 if the script never stops), and `--debug.scriptWindow.allowIoOsAccess=true` (allows Lua file I/O, needed to write trace/diff files). These come from a secondary source, so verify them against `--help`. — [skillsmp: dotnes nes-emu-debug skill](https://skillsmp.com/skills/jonathanpeppers-dotnes-github-skills-nes-emu-debug-skill-md)
- **mesen-agent** (atonamy) is a fork of Mesen2 (~2.1.1) described as "a native, windowless emulator, debugger, and evidence-capture toolkit designed for AI coding agents." Features:
  - JSON Lines on stdout with a final summary
  - frame budgets and controller input schedules, with isolated `--home` dirs for deterministic runs
  - breakpoints, stepping, disassembly, call stack, traces and code/data logging
  - memory reads/dumps, full state JSON, and save-state load/save
  - Lua assertions, PNG/AVI/GIF/WAV capture
  - exit codes 0 (ok), 2 (bad args), 3 (ROM/artifact fail), 4 (timeout), 5 (Lua fail)

  It supports SNES and installs an agent skill through the skills CLI. The page says upstream Mesen2 is archived, which I did not independently verify. — [GitHub: atonamy/mesen-agent](https://github.com/atonamy/mesen-agent)
- The Mesen trace logger keeps 30,000 instructions of recent history, can log to disk, takes a custom format string, and accepts conditions in breakpoint syntax. — [Mesen trace logger doc](https://www.mesen.ca/docs/debugging/tracelogger.html)
- BizHawk has a documented Lua function list, and there is a TASVideos thread on controlling its tracelogger from Lua. BizHawk tracelogs are an input format DiztinGUIsh accepts. — [TASVideos BizHawk Lua functions](https://tasvideos.org/BizHawk/LuaFunctions); [TASVideos forum: Lua tracelogger](https://tasvideos.org/Forum/Topics/19937); [DiztinGUIsh HELP](https://github.com/IsoFrieze/DiztinGUIsh/blob/master/DiztinGUIsh/dist/HELP.md)
- There is a TASVideos thread specifically about trouble finding SMAS SMB memory addresses. — [TASVideos forum post 318981](https://tasvideos.org/Forum/Posts/318981)

### Inferences
- **Recommended discovery loop (agent-driven, no GUI):**
  1. Make a save state just before the behavior of interest. This is the one manual step, or it can be scripted with an input schedule.
  2. Run a Lua script that registers write callbacks on candidate RAM (from the RAM map). It logs `(frame, address, value, PC)`, where PC comes from `emu.getState()`, and writes the log to a file.
  3. Run it twice, with and without the triggering input, and diff the logs to isolate the writer PC.
  4. Look up that PC in Maseya's asm or the NES SMBDIS equivalent.

  This replaces SNES9X's manual breakpoint workflow.
- A write callback that returns a value is a zero-rebuild way to prototype a change (for example, forcing a RAM value) before writing the asm patch.
- Make sure the agent passes full 24-bit SNES addresses (for example `$7E075A` or its mirror `$075A`) and checks how Mesen2 expects addresses for the SNES memory type.

### Gaps
- I could not fetch the Mesen2 enum page (SNES `memType`, `memCallbackType`, `eventType` values) or the memory-access page (`emu.read`/`emu.write` signatures, savestate functions). Check the Mesen2 in-app script-window help or the source.
- I did not verify the exact Mesen2 2.x Lua function for reading PC inside a callback (`emu.getState()` field names for the SNES CPU).
- The status of the upstream Mesen2 repo (archived or not) as of Dec 2026 is unverified.

## 3. Known documentation of SMAS SMB1 internals

### Takeaway
SMAS is a 2 MiB LoROM SlowROM image with no header and checksum 0xAA5C. The RAM maps (Data Crystal, mirrored from SMW Central) are thin and incomplete. SMB1 in SMAS keeps a layout closely related to the NES game, so the NES SMB RAM/ROM maps and SMBDIS.ASM are the richest practical documentation.

### Cited Findings
- **Data Crystal SMAS page:**
  - LoROM, not interleaved
  - 2 MiB, SlowROM (200 ns)
  - 8 KiB battery SRAM
  - no header
  - checksum 0xAA5C (good), CRC32 925637C7
  - Rev 1.0, NTSC, internal name "SUPER MARIO ALL_STARS"

  It links ROM, RAM, SRAM and TBL subpages and SMW Central maps, and calls itself "rather stubbly". — [Data Crystal: Super Mario All-Stars](https://datacrystal.tcrf.net/wiki/Super_Mario_All-Stars)
- **Data Crystal SMAS RAM map (SMB1 section, from SMW Central, marked unfinished):**
  - `7E0000` (8 bytes): scratch
  - `7E0008`: unused scratch
  - `7E0009`: frame counter
  - `7E000A`–`0C`: player action (jump/dash, up/down, left/right states, not raw pad)
  - `7E000D`: previous frame's `000A`
  - `7E000F`: player's current action (pipe, vine, fade...)
  - `7E0010` (8 bytes): sprite onscreen flags

  — [Data Crystal: SMAS RAM map](https://datacrystal.tcrf.net/wiki/Super_Mario_All-Stars_(SNES)/RAM_map)
- The SMW Central SMAS memory map exists but was called incomplete in Oct 2025. — [NESdev forum: SMAS Hacking](https://forums.nesdev.org/viewtopic.php?p=305112)
- Addresses discussed for SMAS SMB1/SMB2J in that thread:
  - RAM: `$075A`, `$07B1`, `$0788`, `$07A2`, `$0B00`, `$0B09`, `$0146`, `$0238`
  - `$1603`: sound-effect ID
  - ROM code locations: `$0D:9AFB`, `$03:C6A4`

  Known SMAS bugs discussed: the extra-life sound ID was corrected from `#$01` to `#$05` via `STA $1603`; there is a suspect Podoboo init (`STA $0B00,x` vs `STZ`); and the SMB2J enemy buffer was extended from 5 to 9 slots, with the special item slot now the 10th. — [NESdev forum: SMAS Hacking](https://forums.nesdev.org/viewtopic.php?p=305112)
- NES SMB has its own Data Crystal RAM and ROM maps. — [Data Crystal: SMB RAM map](https://datacrystal.tcrf.net/wiki/Super_Mario_Bros./RAM_map); [Data Crystal: SMB ROM map](https://datacrystal.tcrf.net/wiki/Super_Mario_Bros./ROM_map)
- Level format: see bonimy/MushROMs (SMB1 level format doc). — [GitHub: bonimy/MushROMs](https://github.com/bonimy/MushROMs)

### Inferences
- Background knowledge, unverified here: many SMAS SMB1 RAM addresses match NES SMBDIS labels. `$075A` is NES `NumberofLives`, and `$09` `FrameCounter` matches. Some low zero-page entries appear shifted. The SMAS map puts "player action" at `$0F` and onscreen flags at `$10`, while NES SMBDIS has `GameEngineSubroutine=$0E` and `Enemy_Flag=$0F`. Treat NES addresses as **candidates to confirm with a write-watch script**, not as truth.
- The lowest-risk SMB1 changes are data edits (level/enemy tables, located via SMBDIS table names plus a byte-pattern search in the SNES ROM). They avoid code relocation entirely.

### Gaps
- I did not fetch the contents of the SMAS ROM map page, so there is no confirmed list of the SNES banks holding SMB1 code, level data or enemy data.
- I found no complete NES-to-SMAS address cross-reference table. Building one (by pattern-matching SMBDIS against Maseya's SMB1 bank) would be a high-value agent task.

## 4. Patch-based workflow (asar, freespace/hijacks, version control, regression tests)

### Takeaway
Keep the clean ROM out of git and treat it as a build input. Commit only asar `.asm` patches plus a build script that copies the clean ROM, applies patches and fixes the checksum. Verify with headless Mesen2 Lua tests that load a save state, run N frames with scripted input, and assert RAM values or a frame/screenshot hash, using the exit code as pass/fail.

### Cited Findings
- Maseya's disassembly already uses asar with VS Code build tasks and an emulator launch config. — [GitHub: Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly)
- asar note: `MVN`/`MVP` take `dest, src`, which is backwards from most assemblers (an xkas legacy). `BRK`/`COP`/`WDM` assemble as 2 bytes. — [asar manual: 65816 instructions](https://rpghacker.github.io/asar/asar_2_beta/arch-65816.html)
- In the Mesen test runner, `emu.stop(exitCode)` sets the process exit code and marks a test as pass or fail. — [Mesen Lua API reference](https://www.mesen.ca/docs/apireference.html)
- mesen-agent provides deterministic runs (frame budgets, input schedules, isolated home), save-state load/save, Lua assertions, screenshots and a JSON summary. It is built for exactly this agent build-run-verify loop. — [GitHub: atonamy/mesen-agent](https://github.com/atonamy/mesen-agent)
- Mesen can export edits as an IPS patch. — [Mesen SNES debugging docs](https://www.mesen.ca/snes/docs/debugging.html)

### Inferences
- Background knowledge, unverified in this session:
  - Typical asar hijack pattern: `lorom`, then `org $XXXXXX` / `JSL MyHook` / `NOP` padding over the original instructions, then `freecode`/`freespace` + `autoclean` for the new routine. The routine re-executes the overwritten instructions and ends in `RTL`.
  - `pushpc`/`pullpc` and `assert` (for example, asserting that a hijack does not overrun) help keep patches safe.
  - asar fixes the internal checksum by default.
- Since SMAS is exactly 2 MiB LoROM, freespace may be scarce. An agent should scan for long runs of `$FF`/`$00` or expand the ROM, and should record the patch's freespace usage in comments.
- Suggested test pyramid:
  1. Build reproducibility: unpatched build hash == clean ROM.
  2. Patch apply: asar exits 0, with no freespace overlap.
  3. Behavior: a Lua test from a save state asserts specific RAM (lives, powerup state, enemy slot IDs) after scripted inputs.
  4. Visual: a screenshot hash or golden PNG compare at a fixed frame.

  Keep save states and golden files in git, since they are small.

### Gaps
- I could not fetch asar's directive and CLI chapters (404s), so exact flag names (checksum, `--symbols=wla`, `--no-title-check`) and freespace semantics are not cited.
- I found no published, ready-made regression harness specific to SMAS.

## 5. Pitfalls (bank/mapping, checksum, expanded ROM, header, DMA/NMI timing)

### Takeaway
The main traps are LoROM address-to-file-offset confusion, copier headers on user dumps (the clean ROM has none), checksum recomputation, tools loading at the wrong base, and changes that push the NMI routine past vblank.

### Cited Findings
- The clean SMAS dump is headerless, LoROM, 2 MiB, checksum 0xAA5C. — [Data Crystal](https://datacrystal.tcrf.net/wiki/Super_Mario_All-Stars)
- Maseya warns that adding or removing code in the disassembly may break the ROM, because of unlabeled ROM-access opcodes and DMA tables, which are hard-coded pointers. — [GitHub: Maseya/SMAS-Disassembly](https://github.com/Maseya/SMAS-Disassembly)
- DiztinGUIsh notes that some ROMs need an asar fix for relative branch addressing. — [DiztinGUIsh HELP](https://github.com/IsoFrieze/DiztinGUIsh/blob/master/DiztinGUIsh/dist/HELP.md)
- In the Quesma experiment, Ghidra loaded the ROM at the wrong base address. Claude spotted it and recommended rebasing, but the MCP tool lacked write access, so the human had to do it. Mapping errors are a real, recurring LLM-tooling failure point. — [Quesma blog](https://quesma.com/blog/ghidra-mcp-unlimited-lives/)
- Mesen's Event Viewer visualizes register reads/writes and NMI/IRQ timing, which is useful for checking that patches do not push work out of vblank. — [Mesen SNES debugging docs](https://www.mesen.ca/snes/docs/debugging.html)

### Inferences
- Background knowledge: LoROM file offset = `(bank & 0x7F) * 0x8000 + (addr - 0x8000)`. Banks `$80+` mirror `$00+` (FastROM mirrors), and RAM `$7E:0000-1FFF` mirrors at `$00-3F:0000-1FFF`. Agents should always state which space (SNES address vs file offset) a number is in, so give the agent a tiny `snes2pc`/`pc2snes` helper script.
- If the user's ROM is 2 MiB + 512 bytes, it has a copier header. Strip it, or the asar header handling and all offsets shift by `$200`.
- Hooks inside NMI or PPU-upload code must stay short. Prefer hooking game-logic routines, which run outside NMI.
- The SMB2J enemy buffer was extended from 5 to 9 slots, so SMAS slot indices differ from NES docs for some games. Verify slot indices before porting NES enemy hacks. — derived from [NESdev forum](https://forums.nesdev.org/viewtopic.php?p=305112)

### Gaps
- I found no SMAS-specific documentation of which bank holds SMB1's NMI handler or how much vblank headroom it has.

## 6. Anecdotes/lessons from people using LLM agents for ROM hacking/RE

### Takeaway
LLM agents do well at pattern-recognizing low-level code (load/decrement/store idioms, hardware registers) and at running an assemble-test loop. They are poor at whole-program context, and they are often confidently wrong. Results are strongest when the agent has a tool layer (a disassembler via MCP or CLI, a headless emulator) and a hard verification step.

### Cited Findings
- **Quesma (Claude + GhidraMCP on Atari River Raid):**
  - Claude identified the platform from hardware registers, spotted the wrong load address (rebase to `$A000`), and found the lives decrement by searching for a load/decrement/store pattern, then proposed `DEY`(`$88`) -> `NOP`(`$EA`). The patch was applied with `printf`/`dd` and verified in an emulator: lives stayed at 3.
  - Failures: it misidentified the game as Centipede ("confidence did not match accuracy"), was weak on broader context and sprite data, and MCP tool calls were slow (~30 s each).
  - The Claude -> MCP -> Ghidra extension -> Ghidra chain had four failure points.

  — [Quesma blog](https://quesma.com/blog/ghidra-mcp-unlimited-lives/)
- **Claude Code on N64 ROM hacks:** it used Capstone to find and patch video-mode settings so NTSC hacks run on PAL, starting from ROM header checks. — [AlexTech.ai](https://www.alextech.ai/en/news/claude-code-reverse-engineers-n64-rom-hacks-for-pal-compatibility/)
- **Bishop Fox:** Claude Sonnet 4.5, using Binary Ninja via MCP in Claude Code, reversed a proprietary SonicWall encryption scheme with light supervision. A manual approach stalled until humans suggested another route. Their framing is "senior-level skill, junior-level autonomy." — [Bishop Fox](https://bishopfox.com/blog/cracking-firmware-with-claude-senior-level-skill-junior-level-autonomy)
- An overview argues that agents do well at driving Ghidra/IDA and reporting addresses but need human checks. Without a debugger, LLMs tend to guess memory layouts and jump targets. — [DEV Community](https://dev.to/kausarraza/ai-reverse-engineering-in-2026-how-llm-agents-drive-ghidra-and-ida-and-where-they-fail-3270)
- A Hacker News commenter (July 2025) said Claude 4 in agent mode, running the assembler and fixing errors in a loop, produced much more reliable assembly than earlier LLMs. — [HN 44440983](https://news.ycombinator.com/item?id=44440983)
- mesen-agent exists precisely because GUI debuggers do not suit agents. It provides JSON output and documented exit codes. — [GitHub: atonamy/mesen-agent](https://github.com/atonamy/mesen-agent)

### Inferences
- For this project, the most effective agent loop:
  1. **Ground in text:** clone Maseya's asm, check that it rebuilds identically, and keep SMBDIS.ASM alongside for labels.
  2. **Locate:** grep the asm for the RAM address or the NES label equivalent. If that is ambiguous, run a headless Mesen2/mesen-agent Lua write-watch from a save state and diff the logs to get the exact PC.
  3. **Change:** write an asar patch file (a hijack in freespace, or a data edit).
  4. **Rebuild:** a script copies the clean ROM, applies asar, and checks the checksum and size.
  5. **Verify:** a headless Lua test loads the state, runs scripted input, asserts RAM or screenshot, and exits with a code. The agent iterates on failures. Humans only spot-check gameplay.
- Because agents are confidently wrong about context, every claim about "what this routine does" should be confirmed by one runtime observation (a callback hit or RAM change) before patching.
- Text tools plus a CLI emulator avoid the slow, fragile MCP-to-GUI chain Quesma described. This fits the user's experience that GUI debugging (SNES9X) was too slow.

### Gaps
- I found no public write-up of an LLM agent hacking SMAS or any SNES 65816 game specifically. The closest anecdotes are 6502 (Atari), N64 and firmware.
- I found no quantitative success-rate data. The sources are blogs and forum posts, and some are promotional.
