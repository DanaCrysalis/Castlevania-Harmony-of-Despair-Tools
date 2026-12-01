# Nathan's two known bugs: root-cause analysis (offline, 2026-11-30)

**Status:** bug 1 (Tackle) cause found in the game code, fix written in `tools/nathanmodule` with offline tests;
not seen in game yet. Bug 2 (shots near slopes and walls) is five separate limits of the port's own terrain sweep.
Causes and fixes are written below; nothing is changed yet. No game was started for this analysis.

Sources:
- Simon's module (Nathan's template), as the recompiler wrote it:
  `work/player_modules/wrexxial/dllTest12/generated/dlltest12/hodmod_recomp.0.cpp`. The vtables were read from the
  unpacked image of `dllTest12.dll` (image base 0x836C0000).
- The exe: `recomps/wrexxial/HarmonyRecomp/generated/default/harmonyrecomp_recomp.20.cpp`.
- Dana's original: `work/cvhdmods_dl/x/CVHDmods-main/mods/nathan/src`.
- `COLLISION_PROBES_FLOOR.md` and `COLLISION_PROBES_WALLS.md`.

## 1. The Tackle stops dashing after an MP refusal

**Report** (`proxy_notes/KNOWN_BUGS.md`): the Tackle is refused once for lack of MP. From then on the same input
takes the MP but doesn't dash.

### Cause: every Tackle is paid twice (confidence: high on the code, medium-high that it explains the report)

The game itself already checks and pays a command's MP:

1. **Matcher** `82449A40` (exe, called from the actor update `82446AD8`). It matches the input and asks player
   vtable entry 268 (0x430) what the command is. For type 10 (Martial Art) it reads the cost, the u16 at +34 of the
   row pointer from `8246E8E8`. That pointer is the row start + 4, so the field is row +0x26, the 15 MP that Dana's
   `nathan_card_drops.py:34` writes. The matcher then calls entry 89 (0x164) with that cost in f1.
2. **Entry 89** `836D4360` stores the request: +352 = 1 (the request flag, cleared every frame by `836D2200`
   entry 4), +356 = the state (37), +364 = the row, +376 (0x178) = the cost. While +356 is non-zero it ignores
   new requests.
3. **Command starter** `836DD610`. The neutral states' updates call it, all inside the player update
   `836D1FC8`. It needs the request flag, +556 == 1, +596, and **MP (entry 36, 0x90 = `836D26E8`, stats+8) >= the
   cost**. When all hold, it ends the current state (state vtable +0x10), queues state 37 (entry 86, 0x158 = +580),
   copies +356 to +360, **pays the cost (entry 37, 0x94 = `836D2778`, adds -cost to stats+8, clamped)**, and
   returns 1. Otherwise it returns 0 and pays nothing.
4. **The next player update** (`836D1FC8`, 836D2054..20CC) applies +580 through set-state `836D46B0`, which resets
   the state timer +0x238. It calls the new state's enter, which is state 37's vtable `836C2DB0`
   [0] = `836D16C8`, i.e. our `BeginTackle`, and then its update `836D17A8` (`UpdateTackle`).

`BeginTackle` (`tools/nathanmodule/src/nathan_tackle_guest.h:87-91` before the fix; the same in Dana's
`nathan_tackle_guest.h`) said "nothing native pays it" and called `SpendMp(cost)` again. So each Tackle cost
**2 × 15 MP**:
- MP below 15: the starter refuses. No state change, no MP taken: the visible "refusal".
- **MP from 15 up to 30: the starter takes 15 and enters state 37, then `BeginTackle` refuses**: it sets
  `kTackle` = 2 and sets no motion, and the update ends the state through `EndTackle` (state vtable +0x10 =
  `836DCB18`). The player sees the MP taken and no dash. This is the reported symptom.
- MP 30 or more: 30 MP taken, a normal dash.

After one refusal the player is low on MP. Nathan regains about 2 MP a second (`mp_regen`), and every try at
15-29 MP drains another 15, so the player rarely gets back to 30 while testing. That reads as "from then on".
Nothing else lasts past a refusal: the state timer is reset by set-state, `kTackle` is cleared by `EndTackle` and
the exit hook, and +356/+360 are cleared by the next set-state to another state. Dana's "15 MP" note was most
likely read from the Martial Arts menu (the row's value).

There is a second effect of the same cause. The starter's 15 MP is spent inside a native update with nothing in
`kTacklePaid`, so `sub_836D1FC8`'s MP window counted it as a sub-weapon throw. With Pluto + Manticore half of it
came back; with Pluto + Serpent it could fire the extra sub-weapon. This is the R5 symptom in `DANA_HANDBACK.md`:
the record added then covered only `BeginTackle`'s second payment.

### Fix (done, `tools/nathanmodule`, not seen in game)

- `nathan_tackle_guest.h` `BeginTackle` (line 95 on): it pays nothing when the row has a cost. The starter already
  refused or paid. Only a row with cost 0 pays the balance cost `kTackleMp` here, as a fallback.
- `nathan_module.cpp` `REX_EXTERN(sub_836DD610)` (line 132): it wraps the starter. When the request is for the
  Tackle's row (`TackleIndex`, +0x16C) and the starter returns 1, it adds the MP that disappeared during the call
  to `kTacklePaid`. The `sub_836D1FC8` hook then leaves it out of the MP window.
- Tests (`test/test_nathanmodule.cpp`, the Tackle block): the starter's payment is recorded only for the Tackle's
  row and only when the starter accepts. `BeginTackle` doesn't pay again and dashes even with MP below the cost
  left over. A row without a cost still pays and refuses as before. 80 passed; the real library builds
  (`test_nathanmodule.py --build`).

### Game test that confirms it

On a game copy, with the lock, Nathan alone, in any stage:
1. Read MP (stats +8; the player block's +88 is stats). Set MP to 25, for example through the debug MP poke the
   release tests use, then do the Tackle. **Before the fix:** MP 25 → 10, no dash. **After:** MP 25 → 10 and a
   dash.
2. MP 14: the Tackle is refused with no MP taken, in both builds.
3. Full MP, 3 Tackles in a row, each 15 MP after the fix (30 before).
4. With Pluto + Manticore active: a Tackle costs the full 15 (no 7 back). With Pluto + Serpent: no extra
   sub-weapon on a Tackle.

`work/release_tests/tacklewatch.py` (named in KNOWN_BUGS) can log MP, `kTackle` and state 37 frame by frame for
step 1. The folder is not in this checkout; any memory reader that logs stats+8 and player+572 per frame does the
same job.

## 2. Nathan's shots near slopes and walls

**Report** (CHANGELOG "Known bugs", `proxy_notes/KNOWN_BUGS.md` lines 12-17). In Dana's original none of these shots
met terrain at all: he asked `823C2340`, which answers only the water bit. The port added `SweepTerrain`
(`nathan_projectiles_guest.h:281-330`, commit 9cb2e3c and review rounds 3-7). The five cases below are limits of
that sweep, accepted in the 2026-11-24 reviews. None of them is a crash.

How the sweep works (`nathan_projectiles_guest.h`):
- `WallTerrain` uses the two wall probes with slopes on (r6 = 1). Those probes see full blocks, walls, ceilings and
  ceiling slopes (bit 0x02). **Floor slopes (0x01 without 0x02) are invisible to them** (WALLS §3-4).
- The floor push `823C2D80` (r6 = 0, one-way floors included) counts only while the shot moves down
  (`down`, line 312).
- A shot whose **centre starts in terrain** may leave it only while it is under 0.25 s old and moves toward
  Nathan's body centre (line 315). Otherwise its first step hits.

| # | Symptom | Cause (file:line) | Confidence |
|---|---|---|---|
| a | An arc (Diana + Mandragora rocks or the Cockatrice blob, the Pluto bone/axe) cast facing **up a slope** ends at once | Diana's shots spawn 45 px ahead and 26 px up (`nathan_dss_combinations.h:94`). Under a 45° slope rising ahead, that point is ~19 px under the surface: below the 16-px slope cell, in the full block (0x03, wall bit) under it. The centre starts in a wall and moves away from Nathan, so it is not exempt (line 315) and blasts at once. For the Pluto arcs (20 px ahead, `AdditionalSubweaponShot`) the start is near the surface; their 8×6 edge points start in the slope or block, and the fall half of the arc counts floors. | high for Diana; medium for Pluto (depends on the slope cells) |
| b | The Diana + Golem ground wave cast into a step up to 3 cells high climbs onto it | On its first frame the wave may climb 48 px (`nathan_dss_combinations.h:160`). That was meant for a wave spawned under a rising slope, but it lifts it just as well onto any step up to 48 px (3 cells). | high (the code says so) |
| c | Saturn's attribute familiar shots aimed steeply up, with Nathan's back near a wall, are lost | The familiar hovers 28 px behind Nathan and 42 px up (line 198), inside the wall at his back. A shot aimed at a target above (line 194) has its centre in the wall and moves up, away from Nathan's centre (which is below it), so the line-315 exit doesn't apply and it dies on its first step. | high |
| d | A Diana fireball can appear past a 1-2 block wall Nathan touches | It spawns 45 px ahead (line 94). A wall 16-32 px thick right in front of Nathan lies between him and the spawn point, and the sweep starts at the spawn point, so the shot never crosses the wall. | high |
| e | Level and rising shots go into floor slopes | `down` is false for them (line 312), so only the wall probes count, and those don't see floor slopes. One-way floors are left out on purpose; floor slopes go with them. Dana's original has this too. | high |

### Proposed fixes (not implemented: each changes gameplay and needs its own game test)

1. **Spawn sweep (fixes a, c and d).** In `AddProjectile`, or a helper that the spawn sites call, sweep from Nathan's
   body centre (`owner+0x8EC/0x8F0`) to the spawn point with `SweepTerrain` (walls only, `floors=false`).
   - If the sweep meets a wall or slope block, spawn the shot at the last free point.
   - A shot aimed into the wall still hits it on its next step, so the line-315 exit can then be removed or kept as
     a fallback.
   - For (a) this lifts nothing: the shot starts between Nathan and the slope and rises from there.
   - Risk: shots cast against a wall now blast at Nathan's side, not past the wall. That is CotM-like.
   - It is one shared rule, so it needs a design review (cross-cutting: Opus) and the Sonnet review loop.
2. **Ground wave (b).** Allow the 48-px first-frame climb only while the probe point is in a floor *slope* cell
   (raw cell `823C31D8`: `c & 0xC0` set, `c & 0x02` clear). Everywhere else keep the 8-px climb: a full step ends
   the wave as a wall does. Alternatively, spawn the wave at Nathan's x and let it climb at 8 px a frame.
3. **Floor slopes for level shots (e).** In `SolidTerrain` with `floors=false`, read the raw cell. If it is a floor
   slope cell, ask the floor push (`r6 = 0`) and count it. One-way floors stay jump-through. The floor push with
   r6 = 1 can't be used: it drops floor slopes along with one-way floors (FLOOR §4, the `passthrough` test comes
   before the slope branch).

Game tests that confirm the causes (stage with a 45° slope and a 1-cell wall, e.g. the test level's slope room):
- (a) Diana + Mandragora facing up the slope: log the shot slot's age at blast (0 or 1 frame = cause confirmed).
- (b) a 2-cell step 40 px ahead, Diana + Golem: the wave ends up on the step.
- (c) back to a wall, Saturn familiar, target above: no shot slot survives a frame.
- (d) touching a 1-cell wall, Diana: the fireball's first x is past the wall's far edge.
- (e) a level shot into a floor slope: it keeps flying under the surface.
Captures need frame sequences or projectile-slot memory reads (player extension, `ProjAddress`), not single
screenshots.

## Decisions taken while the user was asleep

- Bug 1 fixed in the module only. The proxy is not needed: the wrapped function is in Nathan's own module (Simon's
  template), and no base-game enemy or AI is touched. The HoD-proxy session was told before the edit.
- Bug 2 left as documented limits. The fixes change how shots behave and need game tests first.
