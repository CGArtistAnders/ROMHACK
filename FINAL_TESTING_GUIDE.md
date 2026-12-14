# Final Testing Guide - Find The Correct Offset

## ✅ What We Know

**Sprite ID 0x06 = TOAD** (confirmed by sprite identifier)

Now we need to find which **OFFSET** has the first Goomba.

---

## 🎯 The 7 Toad Test ROMs (All Sprite 0x06)

Test these in priority order:

### **Priority 1: Most Likely** ⭐⭐⭐
```
test_208365__cluster1_toad06.sfc
  Offset: 0x208365
  
  → Load in SNES9X
  → Play Level 1-1
  → If first Goomba becomes RED/WHITE Toad = SUCCESS! ✅
```

**Why first:** 4 variants at this offset suggests highest confidence

---

### **Priority 2: Good Fallback** ⭐⭐
```
test_208253__cluster0_toad06.sfc
  Offset: 0x208253
  (Already tested once - failed, but re-testing to be sure)
  
test_2187F4__cluster6_toad06.sfc
  Offset: 0x2187F4
  (Looks like sprite/tile data)
```

---

### **Priority 3: If Above Fail** ⭐
```
test_2085A1__cluster2_toad06.sfc
test_20886F__cluster3_toad06.sfc
test_2088FE__cluster4_toad06.sfc
test_208A49__cluster5_toad06.sfc
```

---

## 🎮 Testing Steps (For Each ROM)

1. **Load ROM**
   - Open SNES9X
   - File → Open ROM
   - Select test ROM from `patches/`

2. **Start Game**
   - Press Start
   - Let intro play
   - Reach Level 1-1

3. **Check First Enemy**
   - Look at the FIRST enemy on screen
   - Original = Brown Goomba (small creature)
   - **Target = Red/White Toad (mushroom-shaped)**

4. **Record Result**
   - **SUCCESS?** → Report filename + "First Goomba is now Toad!"
   - **FAIL?** → Close and try next ROM

---

## 📋 Quick Test Checklist

```
☐ test_208365__cluster1_toad06.sfc ← Test FIRST
☐ test_208253__cluster0_toad06.sfc ← If above fails
☐ test_2187F4__cluster6_toad06.sfc ← If above fails
☐ test_2085A1__cluster2_toad06.sfc
☐ test_20886F__cluster3_toad06.sfc
☐ test_2088FE__cluster4_toad06.sfc
☐ test_208A49__cluster5_toad06.sfc
```

---

## ✅ Success Indicators

You'll know it's correct when:
- ✅ First Goomba in Level 1-1 is now a **different sprite**
- ✅ Looks like a **red/white Toad** (or other distinct sprite)
- ✅ NOT the normal brown Goomba

---

## 🔧 What Happens Next

**When you find the correct ROM:**

You report:
> ROM: `test_XXXXXX__[name].sfc`  
> Status: SUCCESS  
> Offset: 0x??????  
> First Goomba: Now shows Toad sprite

Then I will:
1. ✅ Confirm offset: `0x??????`
2. ✅ Confirm sprite ID: `0x06`
3. ✅ Create final ASAR patch with these values
4. ✅ Implement dialogue system ("Hej, med dig")
5. ✅ Test everything
6. ✅ Done! 🎉

---

## 💡 Key Insight

We've now **narrowed it down**:
- ✅ Sprite ID: `0x06` (confirmed = Toad)
- ❓ Offset: One of 7 (you'll find it by testing)

Each test takes ~2 minutes. Expected: **5-10 minutes to find the right one.**

---

**Start testing:** `test_208365__cluster1_toad06.sfc` ← Test this first!

Good luck! 🎯
