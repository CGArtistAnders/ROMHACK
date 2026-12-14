# Prioritized Testing Guide (Programmer-Verified)

## Analysis Summary

✅ All 14 test ROMs are valid  
✅ Each has exactly 1 byte changed  
✅ 7 different offsets being tested  
✅ Grouped by likelihood (most variants = higher confidence)

---

## Testing Priority (Based on Data Analysis)

### 🥇 **Priority 1: Offset 0x208365** (4 variants)
**Confidence:** HIGH - Most variants at this offset

**Test these in order:**
```
1. test_208365__cluster1_sprite04.sfc     (sprite 0x04)
2. test_208365__cluster1_sprite05.sfc     (sprite 0x05)
3. test_208365__cluster1_sprite07.sfc     (sprite 0x07)
4. test_208365__cluster1_toad06.sfc       (sprite 0x06) ← Likely Toad
```

**Data Context:**
```
...EA 64 00 64 01 64 02 C2 30 A9 00 00 A2 00 00 A0 00 00 E2 30 80 25 53...
                       ↑ Byte at 0x208365
```

**Analysis:** This looks like it might be data rather than code (note the repeating pattern `64 00 64 01 64 02` - looks like data!)

---

### 🥈 **Priority 2: Offset 0x208253** (3 variants)
**Confidence:** MEDIUM - Three variants, but already tested one (failed)

**Test these:**
```
1. test_208253__cluster0_sprite04.sfc     (sprite 0x04)
2. test_208253__cluster0_sprite05.sfc     (sprite 0x05)
3. test_208253__cluster0_toad06.sfc       (sprite 0x06) ← Already tested, failed
```

**Note:** We already tested `0x208253 → 0x06` and it failed. But try other sprite IDs at this offset.

---

### 🥉 **Priority 3: Offset 0x2187F4** (3 variants)
**Confidence:** MEDIUM - Three variants, good fallback

**Test these:**
```
1. test_2187F4__cluster6_sprite04.sfc     (sprite 0x04)
2. test_2187F4__cluster6_sprite05.sfc     (sprite 0x05)
3. test_2187F4__cluster6_toad06.sfc       (sprite 0x06)
```

**Data Context:**
```
...04 03 02 00 24 05 24 00 08 07 06 00 00 00 27 27...
       ↑ Byte at 0x2187F4
```

**Analysis:** This looks like actual sprite/tile data! The `02 00 24 05 24 00` pattern could be sprite definitions.

---

### 📊 **Lower Priority (Single Variants)**

If Priority 1-3 don't work, test these:

4. `test_2085A1__cluster2_toad06.sfc` - Offset 0x2085A1
5. `test_20886F__cluster3_toad06.sfc` - Offset 0x20886F
6. `test_2088FE__cluster4_toad06.sfc` - Offset 0x2088FE
7. `test_208A49__cluster5_toad06.sfc` - Offset 0x208A49

---

## How to Test

For each ROM:
1. Load in SNES9X
2. Play Level 1-1
3. **Look at FIRST ENEMY**
   - Is it different from normal Goomba?
   - Different color? Different sprite? Different animation?
   - **YES?** → Report success + filename!
   - **NO?** → Try next ROM

---

## Key Insight

**Offset 0x208365 is most likely** because:
- ✅ 4 test variants suggest I found it most reliably
- ✅ ROM context shows `64 00 64 01 64 02` which looks like data, not code
- ✅ This is the first offset to test

---

## Expected Outcome

One of Priority 1-3 offsets will work. When you find it:

**Report:**
> ROM: `test_XXXXXX__[name].sfc`  
> Status: **SUCCESS**  
> First Goomba now shows: [description]

Then I'll:
1. ✅ Confirm offset
2. ✅ Identify correct sprite ID
3. ✅ Create final ASAR patch
4. ✅ Implement dialogue system
5. ✅ Done!

---

## Quick Reference Table

| Priority | Offset | Variants | Status |
|----------|--------|----------|--------|
| 1 ⭐⭐⭐ | 0x208365 | 4 | Test first |
| 2 ⭐⭐ | 0x208253 | 3 | Fallback |
| 3 ⭐⭐ | 0x2187F4 | 3 | Good fallback |
| 4 ⭐ | 0x2085A1 | 1 | Lower priority |
| 5 ⭐ | 0x20886F | 1 | Lower priority |
| 6 ⭐ | 0x2088FE | 1 | Lower priority |
| 7 ⭐ | 0x208A49 | 1 | Lower priority |

---

**Start with:** `test_208365__cluster1_sprite04.sfc`

Good luck! 🎯
