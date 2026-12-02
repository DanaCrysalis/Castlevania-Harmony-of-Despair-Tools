# Player hurtbox on frames without art boxes (8244A450)

**Status (2026-12-03, Opus, RE from code):** solved from code, and the game check passed (runner 26, cb81b61; §5).
Question: runner 26 saw a hurtbox in game on frames whose body art has no box (365 of Soma's 415 frames). Where does it come from?

**Answer:** from a **default body box per character**. The character module supplies it (ctrl entry 164) and the
exe copies it into the entity every frame. `8244A450` uses it for **every box index the current frame's art does not
have**, and always builds at least one box, so a frame with no art box still gets box 0, the hurtbox. It is not the
previous frame's box.

## 1. The builder `8244A450` [code]

- `n = 8225B9F0(sprite, frame) & 0xFFFF` gives the art's box count. It is stored at entity+0x990, but **when n is 0,
  entity+0x990 is set to 1**. If ctrl vt+0x1E4 returns true and the count is 1, the count becomes 2 (a body-attack
  state [inferred]).
- Box `i` runs from 0 to entity+0x990 − 1:
  - **`i < n`:** box `i` of the art (`823D34E0`), offset by the feet point: x + box.x0, x + box.x1, y + off + box.y0,
    y + off + box.y1. Here x = entity+0x8D4 and y = entity+0x8D8. `off` comes from `8244A350`: 0.0 in the usual case.
    With the capability bit 0x200 (vt+0x428), or when vt+0xA8 is true, it uses entity+0x984 or entity 164's bottom
    minus a constant instead (not traced further).
  - **`i >= n`:** the default box: **L = x + e[0x980], T = y + e[0x984], R = x + e[0x988], B = y + e[0x98C]**. There is
    no flip; every default box is symmetric in x.
- Index 0 goes to `8244AD30` and is registered as the **hurtbox**: attribute 0x80000008 | entity+0xB38, through
  `823C4C40`. Index 1 is the attack box (the existing notes cover it). Indexes 2 and up are skipped.

## 2. Where entity+0x980..0x98C come from [code]

- The player update `82447D40` calls ctrl entry 164 (vt+0x290) **every frame** with four out pointers and r8 = 0, and
  stores the results at entity+0x980/984/988/98C. Init `82445D78` does the same once.
- Entry 164 in each module (Soma TU2 `sub_830A1398`, plain rva 0x11390) does this:
  `if (ctrl+308 == 1 && !r8) crouch box else standing box`. Each box is four float constants in the module.
- **ctrl+308 is the posture.** Soma's crouch enter (state 7, rva 0x1EB38) and state 8's enter write 1. Stand-up
  (state 9) writes 0, and the air and other states write 2 or 3. The crouch attack (24) writes nothing, so it keeps the
  crouch's 1.

## 3. The boxes (L, T, R, B, relative to the feet point; y grows down) [code, plain modules]

| Module | rva | Standing (ctrl+308 ≠ 1) | Crouched (ctrl+308 == 1) |
|---|---|---|---|
| Soma | 0x11390 | −4, −40, 4, −1 | −4, −16, 4, −1 |
| Simon | 0x112A8 | −4, −30, 4, −1 | −4, −16, 4, −1 |
| Charlotte | 0x11380 | −4, −40, 4, −1 | −4, −16, 4, −1 |
| Jonathan | 0x11488 | −4, −43, 4, −1 | −4, −16, 4, −1 |
| Shanoa | 0x11298 | −4, −43, 4, −1 | −4, −16, 4, −1 |
| Julius | 0x113F8 | −4, −40, 4, −1 | −4, −16, 4, −1 |
| Yoko | 0x111B8 | −4, −40, 4, −1 | −4, −16, 4, −1 |
| Fuma | 0x111C0 | −4, −30, 4, −1 | −4, −16, 4, −1 |
| Alucard | 0x11380 | −4, −19, 4, 24 | −4, 9, 4, 24 |
| Axe Armor | 0x112B8 | −4, −8, 4, 24 | −4, 9, 4, 24 |
| Maria | 0x11378 | −4, −10, 4, 21 | −4, 7, 4, 21 |
| Richter | 0x11590 | −4, −20, 4, 23 | −4, 9, 4, 23 |

Richter's entry 164 (ctrl vtable rva 0x2DA8, word 164) is written differently: r8 set → standing; else ctrl
vt+0x3C0 == 40 → **crouched**; else crouched when ctrl+308 == 1. Standing constants rva 0x2224-0x2230; crouched
L/R/B from rva 0x30CC0-0x30CC8, T at 0x2234.

Simon's standing box matches `AXEARMOR_TEMPLATE_RE.md`. Alucard, Axe Armor, Maria and Richter put B below the feet point, so
their art origin is probably not the feet [inferred]. Alucard rarely needs the box anyway (7 of 274 frames have no
box). The scan script reads the plain `dll*.dll` images (`hodlib.xexclone.unpack_bytes`), finds
`lwz rX,0x134(r3); cmpwi cr6,rX,1`, and follows the `lis/addi/lfs/stfs` to r4-r7.

## 4. Rule for the Character Viewer

For a frame with **no box 0**, draw the hurtbox as the character's default box from §3, relative to the same origin as
the art boxes. Use the crouched box in states that run with posture 1 (Soma: 7 crouch, 8, 24 crouch attack; 27 may
enter crouched [inferred]), and the standing box everywhere else. A frame that has a box 0 always uses its own box 0.

## 5. Game check (runner 26, cb81b61: PASS)

- Idle (state 1, 120 samples): entity+0x980..0x98C = −4, −40, 4, −1. Held crouch: −4, −16, 4, −1. A held crouch is
  **state 8** (state 7 lasts about 3 samples at the start), so 8 is the main crouched state.
- In jump (11) and stand-up (9) the fields stay −4, −40, 4, −1. That is expected: +0x980 always holds the default
  box, and an art box is used in its place without ever being written there.

The check as queued:

With the hitbox overlay on, Soma standing on a boxless frame: the hurtbox is 8 px wide, from 40 px above the feet to
1 px above them. Crouched (state 7): 8 × 15, from 16 px above the feet to 1 px above.
