-- vram_upload_log.lua  (Mesen 2 / MesenCE)
-- Logs every VRAM upload: DMA transfers to $2118 (with source CPU address, size, VRAM dest)
-- and CPU-driven writes to $2118/$2119 summarised per program counter.
-- Usage: Mesen.exe --testrunner <rom> vram_upload_log.lua   (or load in Script Window)
local MAX_FRAMES = 1800
local out = nil
local okio = io and io.open
if okio then out = io.open("vram_upload_log.txt", "w") end
local function log(s) if out then out:write(s .. "\n") out:flush() end emu.log(s) end

local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local frame = 0
local vramLo, vramHi = 0, 0
local pcHits = {}
local dmaCount = 0

local function pc()
  local s = emu.getState()
  return string.format("%02X:%04X", s["cpu.k"] or 0, s["cpu.pc"] or 0)
end
local function vaddr() return vramHi * 256 + vramLo end

emu.addMemoryCallback(function(a, v)
  if a == 0x2116 then vramLo = v else vramHi = v end
  if a == 0x2117 then log(string.format("f%d VRAMADDR=%04X.w set by %s", frame, vaddr(), pc())) end
end, emu.callbackType.write, 0x2116, 0x2117, emu.cpuType.snes, mem)

local lastAddr, segStart, segPc, segN, nlines = -2, 0, "", 0, 0
local function flushSeg()
  if segN > 0 and nlines < 400 then
    nlines = nlines + 1
    log(string.format("  segment VRAM %04X.w .. %04X.w  (%d writes) by %s", segStart, lastAddr, segN, segPc))
  end
end
local function cpuWrite(a, v)
  local st = emu.getState()
  local va = st["ppu.vramAddress"] or 0
  local p = string.format("%02X:%04X", st["cpu.k"] or 0, st["cpu.pc"] or 0)
  local isLow = (a == 0x2118)
  if va ~= lastAddr and va ~= lastAddr + 1 or p ~= segPc then
    flushSeg()
    segStart, segPc, segN = va, p, 0
    log(string.format("f%d new upload at %s  A=%04X X=%04X Y=%04X DB=%02X VRAM=%04X.w", frame, p,
      st["cpu.a"] or 0, st["cpu.x"] or 0, st["cpu.y"] or 0, st["cpu.dbr"] or 0, va))
  end
  if segN == 0 then
    for ch = 0, 7 do
      local b = 0x4300 + ch * 16
      if rd(b + 1) == 0x18 and nlines < 400 then
        log(string.format("    DMA ch%d mode=%02X src=$%02X:%04X size=0x%04X", ch, rd(b),
          rd(b + 4), (rd(b + 3) << 8) | rd(b + 2), (rd(b + 6) << 8) | rd(b + 5)))
      end
    end
  end
  segN = segN + 1
  lastAddr = va
  local e = pcHits[p]
  if not e then e = {n = 0, first = va} pcHits[p] = e end
  e.n = e.n + 1
  e.last = va
end
emu.addMemoryCallback(cpuWrite, emu.callbackType.write, 0x2118, 0x2119, emu.cpuType.snes, mem)

emu.addMemoryCallback(function(a, v)
  for ch = 0, 7 do
    if (v >> ch) & 1 == 1 then
      local b = 0x4300 + ch * 16
      local dest = rd(b + 1)
      if dest == 0x18 or dest == 0x19 then
        dmaCount = dmaCount + 1
        local src = (rd(b + 4) << 16) | (rd(b + 3) << 8) | rd(b + 2)
        local size = (rd(b + 6) << 8) | rd(b + 5)
        if size == 0 then size = 0x10000 end
        log(string.format("f%d DMA ch%d mode=%02X dest=$21%02X src=$%02X:%04X size=0x%X VRAM=%04X.w (->%04X.w) by %s",
          frame, ch, rd(b), dest, src >> 16, src & 0xFFFF, size, vaddr(), vaddr() + size // 2, pc()))
      end
    end
  end
end, emu.callbackType.write, 0x420B, 0x420B, emu.cpuType.snes, mem)

local function finish()
  flushSeg()
  for p, e in pairs(pcHits) do
    log(string.format("CPU-write loop at %s : %d writes, VRAM %04X.w .. %04X.w", p, e.n, e.first, e.last))
  end
  log("DMA transfers to VRAM: " .. dmaCount)
  if out then out:close() end
  emu.stop(0)
end

emu.addEventCallback(function()
  frame = frame + 1
  if frame >= MAX_FRAMES then finish() end
end, emu.eventType.endFrame)

-- tap Start periodically to get past intro/title
emu.addEventCallback(function()
  local f = frame % 240
  if frame > 200 and f >= 0 and f < 6 then emu.setInput({start = true}, 0) end
end, emu.eventType.inputPolled)
log("vram_upload_log started")
