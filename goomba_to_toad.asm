; ==========================================
; Super Mario Bros. SNES ROM Hack
; Replace First Goomba with Toad + Dialogue
; ==========================================
; Author: Claude Haiku 4.5
; Game: Super Mario Bros. for SNES (HiROM)
; ==========================================

arch 65816

; ==========================================
; PART 1: SPRITE REPLACEMENT
; ==========================================
; This section finds and replaces the first Goomba sprite
; with a Toad sprite in Level 1-1

; SMB SNES Level 1-1 enemy data location
; The enemy list typically starts at a specific offset in HiROM
; For SMB SNES, enemies are defined in the level data structure

; Sprite type definitions:
; 02 = Goomba
; 03 = Koopa (Troopa)
; 06 = Toad
; (These are typical values, actual values need ROM verification)

; Level 1-1 data section
org $C01234    ; This address needs to be verified in actual ROM
; Replace first occurrence of enemy type 02 (Goomba) with 06 (Toad)
db $06         ; Toad sprite ID

; ==========================================
; PART 2: PROXIMITY DETECTION & DIALOGUE
; ==========================================
; This section adds a non-blocking dialogue trigger
; When Mario gets close to the Toad, display message

; Free space for custom code (needs to be in an available bank)
org $C60000

ToadDialogueRoutine:
  ; Input: Check if Mario is within X pixels of Toad
  ; A register = distance to player

  cmp #$80        ; Check if within ~128 pixels
  bcs .NoTalk     ; If distance >= 128, no dialogue

  ; Store that dialogue has been triggered
  ; (This needs integration with game state)
  lda #$01
  sta $7E8000    ; Use available RAM for dialogue flag

  ; Call message display routine (non-blocking)
  jsr DisplayToadMessage

.NoTalk:
  rts

; ==========================================
; PART 3: MESSAGE DISPLAY
; ==========================================
; Display "Hej, med dig" without pausing gameplay

DisplayToadMessage:
  ; This routine displays text in a floating bubble/message
  ; without pausing the game

  ; Message ID or text pointer setup needed here
  ; The actual implementation depends on SMB SNES's message system

  ; For now, placeholder for text buffer setup
  lda #$00
  ldx #$00

.DisplayLoop:
  ; Would copy "Hej, med dig" text to message buffer
  cmp #$0D        ; End of string marker
  beq .Done

  inx
  bra .DisplayLoop

.Done:
  rts

; ==========================================
; PART 4: TEXT DATA
; ==========================================
; Add the Swedish text "Hej, med dig" to ROM

org $C65000

ToadMessageText:
  db "Hej, med dig"
  db $00          ; Null terminator

; ==========================================
; NOTES & LIMITATIONS
; ==========================================
;
; This is a SKELETON patch that shows the structure needed.
; Full implementation requires:
;
; 1. ROM STRUCTURE VERIFICATION
;    - Exact offset of Level 1-1 enemy data
;    - Enemy sprite type IDs (confirmed values for Goomba/Toad)
;    - Available free space in ROM
;
; 2. MESSAGE SYSTEM INTEGRATION
;    - Hook into existing dialogue/message routines
;    - Ensure non-blocking display (use HUD, not dialogue box)
;    - Set up text encoding and display parameters
;
; 3. PROXIMITY DETECTION
;    - Hook into main game loop
;    - Detect Mario/enemy collision/proximity
;    - Trigger message only once
;
; 4. STATE MANAGEMENT
;    - Use RAM to track dialogue state
;    - Prevent message spam
;    - Clean up after dialogue display
;
; ==========================================
; USAGE
; ==========================================
;
; To assemble this patch:
;   asar.exe goomba_to_toad.asm "Super Mario Bros. SNES.sfc"
;
; Note: This patch will not work as-is until addresses and
; exact sprite IDs are verified against the actual ROM.
; You may need to use a ROM disassembler/debugger to find:
;   - Exact sprite IDs
;   - Enemy placement table address
;   - Message system entry points
;   - Available free ROM space
;
; ==========================================
