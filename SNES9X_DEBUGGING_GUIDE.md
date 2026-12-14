# SNES9X Debugging Guide: Finding Goomba Sprite Data

## Goal
Use SNES9X's debugger to find exactly where the first Goomba sprite is defined in Level 1-1, then modify it to a Toad.

## Setup

### Step 1: Start the Game
1. Run `snes9x-x64.exe`
2. Load ROM: `Super Mario Bros. SNES.sfc`
3. Start a new game → Level 1-1

### Step 2: Open the Debugger
- **Menu:** `Debug` → `Debugger` (or press a keyboard shortcut)
- A new window should open showing:
  - CPU state
  - Memory inspector
  - Disassembly view
  - Breakpoint list

---

## Strategy: Trace Enemy Rendering

### What We're Looking For
When the game draws the first Goomba on screen, it must:
1. Read enemy data from ROM/RAM
2. Get sprite graphics and position
3. Draw the sprite to screen buffer

We'll intercept this by:
1. Setting **breakpoints** on rendering functions
2. **Stepping through** code to see memory access
3. **Inspecting RAM** where enemy data is stored
4. **Recording the offset** of the Goomba data

---

## Detailed Steps

### Method A: Memory Search (Easiest)

#### Step 1: Identify Goomba Sprite ID
From SNES9X debugger, look at the **game RAM** while a Goomba is visible:

1. Open debugger (`Debug` → `Debugger`)
2. Find the **Memory Inspector** tab
3. Search for byte values related to enemies
4. Common patterns in many SNES games:
   - Enemy type bytes: `02` (Goomba), `03` (Koopa), etc.
   - Position X/Y: Usually near type bytes
   - Animation frame: Adjacent byte

#### Step 2: Watch for Enemy Data Changes
1. In Memory Inspector, go to address: `$7E0000` (RAM bank)
2. Scroll through or search for repeating patterns
3. When you see a Goomba on screen, note nearby values
4. **Look for:** A sequence like `02 XX XX` (type byte + data)

#### Step 3: Set Breakpoint on Read
1. When you think you found it, right-click the memory address
2. Set **Read Breakpoint**
3. Continue game
4. Debugger will pause when that address is read
5. Check the disassembly - what code is reading it?

---

### Method B: Trace Enemy Loader (More Technical)

#### Step 1: Find Enemy Loading Routine
From the disassembly view:

1. Look for function names or comments like:
   - `LoadEnemies`
   - `InitializeEnemies`
   - `RenderSprite`

2. Set a **Breakpoint** on that function

#### Step 2: Step Through Code
1. Resume game and trigger the breakpoint
2. Use **Step Into** (F11 usually) to trace execution
3. Watch the memory inspector as code runs
4. When you see enemy data being loaded, note:
   - The ROM source address
   - The RAM destination address
   - The data being copied

#### Step 3: Document the Pattern
Example findings might show:
```
ROM Address: $C01234 → "02 00 50 00 02 00 60 00 ..."
                       ↑ Goomba type
                       First Goomba at offset +0

RAM Address: $7E1000 → Enemy data stored here
```

---

## What to Record

When you find the Goomba data, **take a screenshot or note:**

```
FINDING LOG:
============
Goomba Sprite Type ID: ?? (probably 02 or similar)
ROM Offset (Level 1-1): $C0???? 
RAM Location: $7E????
Bytes Pattern: ?? ?? ?? ?? ...
```

---

## Once You Find It

### Quick Test: Hex Edit Method

1. **Close SNES9X** (save state if needed)
2. Open ROM in hex editor (xxd command-line or HxD)
3. Go to the offset you found
4. Change the Goomba type byte to Toad type byte
5. Save ROM
6. Reopen in SNES9X
7. Check if Goomba became Toad ✓

### If It Works
Congratulations! You've found and modified the sprite.
Next: Work on dialogue system.

### If It Doesn't Work
The offset was wrong - go back to debugger and try again.
Document what you tried in memory.

---

## Useful SNES9X Shortcuts

| Action | Shortcut |
|--------|----------|
| Pause/Resume | Space |
| Step Instruction | F11 |
| Step Frame | F10 |
| Run to Cursor | Ctrl+F11 |
| Toggle Breakpoint | F5 |
| View Memory Inspector | (Debugger menu) |
| Go to Address | Ctrl+G |

---

## If You Get Stuck

1. Take a screenshot of the debugger state
2. Note which approach you were using
3. Document what you found so far
4. We can analyze and try a different method next

---

## Pro Tips

- **Pause the game** when a Goomba is on screen before opening debugger
- **Search for patterns:** Enemy data often has consistent structure
- **Watch the disassembly:** Comments/labels might tell you what code does
- **Use breakpoints liberally:** They're free and save time
- **Document everything:** This becomes the ROM map for future hacks

---

## Next Steps After Finding Goomba

1. Update memory with offset found
2. Create ASAR patch with real addresses
3. Assemble patch with ASAR
4. Test in SNES9X
5. If successful: Begin dialogue implementation
