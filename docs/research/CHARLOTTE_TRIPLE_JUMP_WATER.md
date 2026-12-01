# Charlotte's triple jump and water

Bug: with the Charlotte triple jump mod on, Charlotte could get fewer air jumps (often none) after jumping out of water.

**Short answer:** the game treats water as "air jumps never run out". Each swim stroke stores 0 ("no air jump used"),
so she always leaves the water with her double jump ready. Version 1 of the mod turned that store into "add the value".
In water the value is 0, so the add did nothing: she kept the count she had when she went in. If she jumped into the
water after using both air jumps, she came out with none left. Version 2 does what the game does, scaled to the mod:
in water the count is set to 0, and out of water it goes up by 1.

Tags: **[code]** read from the game's instructions; **[inferred]** a reasonable reading that is not fully proven;
**[game]** seen in the game (section 6). Addresses are TU2 (the code both recomps run). Charlotte's module code is
`dllCharlotte`, which runs as x86 in `harmonyrecomp_dllCharlotte.dll` (Wrexxial's builds). "ctrl" is her 840-byte
player controller ([CHARLOTTE_DIVE_KICK.md](CHARLOTTE_DIVE_KICK.md)).

## 1. The two bytes

| Byte | Meaning | Written by |
|---|---|---|
| ctrl+598 (0x256) | air jump used (0 or 1 in the game; a count with the mod) | see the table below |
| ctrl+724 (0x2D4) | in water | `sub_831C3D70` (`stb r4,724(r3)`), ctrl vt+0x1B4; the constructor `sub_831C2800` sets its starting value |

- **+724 is "in water".** The main game's per-frame player update `sub_82446AD8` calls `IsWaterAt(probe)`
  (`sub_823C2340`, collision bit 0x08 or a water collider; [WATER_ARMC02_LEDGES.md](WATER_ARMC02_LEDGES.md) 2.4).
  It passes the result to `player+2340`'s virtual +436 (0x1B4), the setter that stores +724. It does this every
  frame while a game global is set (probably all of gameplay), so the byte follows her in and out of water.
  **[code]** The earlier notes called +724 the
  "infinite double jump" flag, and that is what it does in water.
- **Every write to +598** in her module (all `stb`):

  | Function | What | Value |
  |---|---|---|
  | `sub_831C2800` | constructor | 0 |
  | `sub_831CCA80` | jump enter | 0 |
  | `sub_831CB358`, `sub_831CD1C8` | landing and the jump kick's bounce (which is which: **[inferred]**) | 0 |
  | `sub_831CCE90` | double jump enter (state 12) | `+724 ? 0 : 1` |

  The only readers are `TryDoubleJump` (`sub_831CB278`) and `TryJumpKick` (`sub_831CB1C0`). **[code]**

## 2. What the game does

```
TryDoubleJump:     if (ctrl[598] == 0 || ctrl[724]) enter state 12
doubleJumpEnter:   ctrl[598] = ctrl[724] ? 0 : 1          // and r11,mask; stb r11,598(r9)
```

- In water, every jump press in the air is allowed, and each one stores 0.
- She is still in water when the stroke that takes her out starts, so that stroke stores 0 too.
- So in the base game she always comes out of water with her double jump ready, whatever she used before going in.
  **[code]**. The stroke out starts while she is still in water: inferred from the per-frame update, and seen in
  the game test **[game]**.

## 3. What the mod did (version 1) and why it broke

- Version 1 changed the enter's store `mov byte [ctrl+598], al` into `add byte [ctrl+598], al`.
- It also changed the check to "below 2" (`cmp al,2` / `jb`).
- Out of water `al` is 1, so the add counts jumps. That part was right.
- In water `al` is 0, so the add left the count where it was. The game's reset was lost.
- Example: she jumps, uses both air jumps (count 2), falls into water and swims without touching the floor. Every
  stroke keeps the count at 2. She leaves the water on a stroke and has no air jumps left. That is the user's report:
  "only one jump", the stroke itself. If she went in with one air jump used, she came out with one instead of two.
- Touching the floor under water still reset the count (landing), so walking into water was fine.

## 4. The fix (version 2)

- No single x86 instruction can give "count + 1 out of water, 0 in water".
- So version 2 rewrites the enter's 57 bytes from the branch after its in-water test to the store, at host rva 0x5859F up to (not including) 0x585D8 in all
  four Wrexxial libraries (v0.6.0 and v0.5.1, the release and setup builds alike).

```
original                                   new
jne wet                                    neg r8                  ; r8 = -1 dry, 0 wet (as before)
mov rax,[ctx.r11]   ; 1                    mov [ctx.r8],r8         ; same as before
jmp join                                   and [ctx.r11],r8        ; ctx.r11 = r11 & mask, as before (r11 is 1 here)
wet: xor eax,eax                           mov eax,r8d             ; al = 0xFF dry, 0 wet
join: neg r8                               <address of ctrl+598>   ; the original's own address math, unchanged
mov [ctx.r8],r8                            inc byte [r10+r9]       ; count + 1
mov [ctx.r11],rax                          and byte [r10+r9],al    ; dry: kept; wet: 0
<address of ctrl+598>                      nop (3 bytes)
mov byte [r10+r9],al
```

- **Register state afterwards matches the original.** The guest registers r8 and r11 in the context hold the same
  values. Host r8, r9 and r10 hold the same values (r8/r9 the address, r10 its page offset), and the next instruction (`mov eax,[rcx]`) reloads eax. The flags differ, but the `add eax,0x24` after
  it sets them again before anything reads them. **[code]**
- **Nothing else enters the block.** Inside the host function, only the block's own two branches point into it. The
  PPC function has no label there. **[code]**
- **Each step on its own is harmless.** The writes go in in the order count, check, allow:
  - The new enter alone still stops her at one air jump. Its in-water 0 is the game's own.
  - With the check too, an air jump out of water is allowed only at a count of 2, which never happens, until the last
    write. In water the in-water flag allows it, as in the game. So during those few milliseconds she has no air
    jump out of water, which is harmless. **[code]**
  - The code writes are not atomic (the 57-byte one most of all; the 2-byte check also crosses a 16-byte line: if its
    second byte lands first it reads `84 02`, `test [rdx],al`, which would fault). Their code must not be running
    while they go in. The loader puts this mod in only on a game it starts itself (turned on while the game runs, it
    takes effect at the next start from the Mod Loader). It writes within a few tens of milliseconds after the library
    loads at stage start, long before she can double-jump. The same goes for putting the bytes back when a later write
    fails, which happens right after they went in. Turning the mod off never rewrites code in a running game: it is
    out from the next start.
- **Result:** in water the count is 0, as in the base game. She leaves the water with both air jumps, and the stroke
  out does not use one up **[game]**. Out of water, nothing changed from version 1.

The hodmod format used to allow at most 4 changed bytes per code write. That was our own rule, so a mod couldn't add
code of its own. It now allows up to 64 bytes for a write found through its function (host-func, host-module-func),
and such a write must stay inside that function. Code writes are still limited to built-in mods.

## 5. Checks done offline

- `make_hodmods.py --only charlotte-triple-jump`: in each of the four libraries, each pattern is found once inside its
  function and the expect bytes match.
- `hodmod.check` against the four exes: compatible ("not yet tested in the game").
- The rewritten block decodes as intended and ends at the next original instruction (0x585D8).
- The format's rules: a 57-byte change on a host-aob target is refused; a 1-byte one still parses; over 64 bytes is
  refused; a write running past its function's end is refused; a write running into the next function, where the
  two touch, is refused.

## 6. In-game test (Wrexxial v0.6.0, 2026-11-22 18:51-18:57)

Test level `projects/zz_test_triple_water.json`: the plain test level with a water column (code 0x08) at x 2144-2431,
y 448-735, next to the start, played as Charlotte through the editor's Play. The mod went into the game process's
memory through the Mod Loader's own Session code when her library loaded at stage start. A script sent the keys and
read her controller every 2 ms: +598 (air jumps used), +724 (in water) and +576 (her state; 12 is the double jump).

| Test | Result |
|---|---|
| 1. On land | **PASS.** Jump, then state 12 twice (count 1, then 2); the third air press was refused. |
| 2. Both air jumps used, then into the water | **PASS.** She entered during her second double jump (count 2, in water). The first stroke set the count to 0, and so did every stroke after it. Out of the water: two more double jumps (count 1, then 2). Version 1 would have left none. |
| 3. One air jump used, then into the water | **PASS.** Entered with count 1, the first stroke set it to 0, and two double jumps followed after leaving the water. |
| 4. Strokes in water | **PASS.** Every press in water started state 12 and the count stayed 0 (10-13 strokes per run, none refused). |
| 5. Walk in along the floor, stroke out | **PASS.** Two double jumps after leaving the water. |
| Stroke out of the water | Its enter still saw the water (the count stayed 0), as section 2 expected, so it never used up an air jump. |
| Mod off (the library bytes checked: the game's own) | Base game: one double jump on land, and one after leaving the water. |
| 6. With the jump kick mod | **Not run.** |

The game was closed after each run. Play's copy (HoDEditor_31) and its dlc_packages.txt line were taken out after
the test. The loader's mod list was never changed.
