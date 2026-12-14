# Goomba-to-Toad Mod: Approach Summary

## What We're Doing

Replacing the first Goomba enemy in Super Mario Bros. SNES Level 1-1 with a Toad that says "Hej, med dig" (Swedish: "Hi, with you") when the player gets close.

**Current Phase:** Finding the ROM data location using SNES9X debugger

---

## Why This Approach?

### Why SNES9X Debugger?
✅ **Pros:**
- Real-time inspection of game memory
- See exactly where enemy data lives
- Trace code execution
- Verify changes immediately in emulator
- Build accurate ROM map for future hacks

❌ **Challenges:**
- Requires manual debugging (but we have a guide!)
- Slower than automated tools, but more educational

---

## The 3-Phase Plan

### Phase 1: Sprite Replacement (CURRENT)
**Goal:** Replace Goomba sprite with Toad

**Method:**
1. Use SNES9X debugger to find Goomba data in ROM
2. Identify the byte that defines "Goomba" vs "Toad"
3. Create simple hex edit/ASM patch
4. Test in emulator

**Success:** Goomba appears as Toad on screen

**Effort:** 2-4 hours with debugging

---

### Phase 2: Dialogue System Setup (NEXT)
**Goal:** Add "Hej, med dig" text to ROM

**Method:**
1. Find text data location in ROM
2. Add new string "Hej, med dig"
3. Create message display routine
4. Hook into proximity detection

**Success:** Text appears (can be game-pausing for now)

**Effort:** 2-4 hours once ROM structure known

---

### Phase 3: Non-Blocking Dialogue (FINAL)
**Goal:** Message displays without pausing gameplay

**Method:**
1. Research SMB SNES message/HUD system
2. Create non-blocking display routine
3. Integrate with Toad behavior
4. Final polish and testing

**Success:** Player can move while Toad talks

**Effort:** 4-8 hours (most complex phase)

---

## Your Current Tasks

### Immediate (Next 30 minutes)
- [ ] Read `SNES9X_DEBUGGING_GUIDE.md`
- [ ] Start SNES9X and load ROM
- [ ] Open debugger
- [ ] Explore Level 1-1 in debug mode

### Short Term (Next 1-2 hours)
- [ ] Find first Goomba sprite data
- [ ] Record offset in `memory/snes9x_findings.md`
- [ ] Test hypothesis with hex edit

### Medium Term (Next session, if Phase 1 succeeds)
- [ ] Work on dialogue text data
- [ ] Create message display routine
- [ ] Implement Toad-specific behavior

---

## File Organization

```
ROMHack/
├── Super Mario Bros. SNES (NTSC)/
│   └── Super Mario Bros. SNES.sfc      ← THE ROM
├── asar-asar_19/                        ← Assembler (for patches)
├── snes9x-1.60-win32-x64/              ← Emulator + Debugger
├── SNES9X_DEBUGGING_GUIDE.md           ← HOW TO USE DEBUGGER
├── NEXT_STEPS.txt                      ← CHECKLIST
├── goomba_to_toad.asm                  ← (Will fill in real offsets here)
└── memory/
    ├── MEMORY.md                       ← Memory index
    ├── project_structure.md            ← Tools/layout
    ├── snes9x_findings.md              ← (RECORD YOUR DISCOVERIES HERE)
    ├── goomba_to_toad_mod.md           ← Task details
    └── workflow_and_blockers.md        ← Solution options
```

---

## Success Indicators

### Phase 1 Success:
- [ ] Found Goomba data offset in ROM
- [ ] Identified sprite type byte
- [ ] Changed byte value
- [ ] Toad now visible instead of Goomba in emulator

### Phase 2 Success:
- [ ] Added "Hej, med dig" text to ROM
- [ ] Text displays when triggered
- [ ] Proximity detection works

### Phase 3 Success:
- [ ] Text displays without pausing game
- [ ] Player can move while Toad talks
- [ ] Dialogue disappears naturally

---

## Knowledge Building

As you work through this, you're learning:

1. **ROM Structure** - Where data lives in SNES ROMs
2. **Debugger Usage** - How to trace game execution
3. **Hex Editing** - Modifying binary data
4. **Assembly** - 65816 CPU code (for ASM patches)
5. **Game Architecture** - How SMB SNES works internally

This knowledge transfers to ANY future SNES hacking project.

---

## The Memory System

After each debugging session:
1. Update `memory/snes9x_findings.md` with:
   - ROM offsets you found
   - Byte patterns discovered
   - What worked/didn't work
   
2. I'll review and suggest next steps

3. Next session, I'll remember everything you found

This creates a **running knowledge base** for the project.

---

## Questions Before You Start?

If anything is unclear:
- Read the guide again (it covers common confusion points)
- Take a screenshot and ask - I can interpret debugger output
- Document "stuck points" in memory for analysis

---

## Ready?

**Next file to read:** `SNES9X_DEBUGGING_GUIDE.md`

**Then:** Follow the checklist in `NEXT_STEPS.txt`

Good luck! 🎮
