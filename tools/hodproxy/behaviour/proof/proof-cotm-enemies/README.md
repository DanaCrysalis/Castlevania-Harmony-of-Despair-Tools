# proof-cotm-enemies: the CotM enemies as behaviour scripts

By Dana (danacrysalis), ported with permission. COTM_ENEMIES_BEHAVIOUR_PLAN.md parts D2 and G: Poison Worm, Skeleton
Bomber and Cerberus, their souls and Charlotte's Lightning Orb as Lua beside the compiled overrides in
`tools/cotmmodule/src` (same numbers, same order of decisions).

**Status 2026-11-30 (late):** all ten modules scripted; offline checks done (`offline\engine.cmd`: 66 checks, real
engine, mock game). Not in the shipped mod: `hodlib/cotmkit.py SCRIPTED = False` (when on: plain clones of all ten
modules, Cerberus's without its slot-103 word (L1), + this block; `make_hodmods.cotm_behaviour`). The engine gaps
below are built (offline); `option cerbs own_shots_only` and L1 are done. Next: the side-by-side game checks (the
coordinator's notes `cotm_enemies_behaviour_checks_2026-11-30.md` and `cotm_souls_orb_checks_2026-11-30.md`), then
SCRIPTED on and the compiled port removed.

## Files

| File | What |
| --- | --- |
| `behaviour.txt` | the manifest; `offline\write_mod.py` checks the Mod Loader writes exactly this |
| `common.lua` | entry script: tick accumulator, stage probes, guarded part E calls, puppet rows (`COTM.follow`) |
| `pworm.lua` | `enemy pworm` (Bat clone, instead) and `shot pworm-small` (falling body, beside) |
| `sbomb.lua` | `enemy sbomb` (Bat clone, instead, floor walker) and `shot sbomb-bomb` (puppets, instead) |
| `cerbs.lua` | `enemy cerbs` (Legion clone, instead) and `shot cerbs-shot` (puppets, instead); his orbs and bolts are Lightning Orb spell shots (8, 26) that follow his rows |
| `souls.lua` | `shot pworm-soul` (beside), `cerbs-soul`, `cerbs-orb` (Charlotte's Lightning Orb; also Cerberus's orbs and bolts), `sbomb-soul` (instead), all template zombie_soul (plan part D2) |
| `offline\` | `engine.cmd` builds `engine_test.cpp` against the engine headers and runs it on `write_mod.py`'s folder |

Puppets: the compiled port keeps a 32-byte row per shot in guest memory; here the rows live in the owner's
`hod.vars` (keyed by a never-reused serial, the request's marker), and the shot's `shot_think` follows its row by
velocity. A missing row or owner ends the shot.

## What differs from the compiled modules, by choice

- The worm soul's longer life (8 + 0.5 x level s; the compiled one moves the template's limit +0x32C, which no field
  reaches): the template runs it until 0.1 s before its own limit (3 + 0.25 x level s), then `souls.lua` switches
  the shot to `instead` (`hod.shot_mode`) and crawls it itself (floor probe, `hod.wall`, 640 px/s^2 fall) until the
  compiled limit, then `hod.shot_end` (the template's fade).
- The bomb soul's "explode on a hit" is `hod.shot_keep` (the swallowed "end now", `s.ends`) or a new contact
  (`s.struck`), instead of an s16 override.
- Random numbers come from `hod.rand` (the mod's own stream), not `std::mt19937`.
- The death sequences step one tick per think frame (the compiled ones use the dt accumulator).

## Engine gaps (for the HoD proxy writer)

Severity: **must** = the enemy looks or plays wrong without it; **should** = small visible difference.

| # | Gap | Who needs it | Severity |
| --- | --- | --- | --- |
| E1 | `hod.enemy_sprite(e, {anim, flip, shown, palette})`: Bat template: the sprite request +0x2B8 (`SpriteRequest`: +0x00 anim, +0x54 0, +0x2B 1, +0x28 0, +0x1C 1, +0x10 1.0; +0x30 2 = mirrored); Legion: layer 0 of +0x2C8 (+0x00 is a frame number, +0x29 shown, +0x5C palette u16). Only on change (the scripts already send changes only) | all three | must |
| E2 | Bat template, think `instead`: the sprite position sync after the mod's think (`BatSpriteSync`: copy sprite +0x40..+0x47 to +0xC4) every frame, also during the death sequence; without it the sprite stays where the template last put it | worm, bomber | must |
| E3 | `hod.shot_sprite(s, {anim, flip, shown, rotation, scale_x, scale_y, hide_layers})` for template legion_body: body sprite +0x258 (+0x00 anim with +0x1C apply and +0x10 1.0, +0x29 shown, +0x30 2 = mirrored, +0x50 rotation, +0x38/+0x3C scale); hide_layers: +0x29 = 0 on the layers +0x268..+0x26C (at most 8). The body sprite is hidden at setup until it lands, so without this every puppet is invisible and hit boxes follow the wrong frame | all shots | must |
| B1 | Cerberus's death: the template's death must run **alongside** the sequence (the compiled boss runs Legion's update each frame from s32 on: gauge, chest, clear at once), with each frame: layers 1-30 hidden again, the template's own requests dropped (keep only the mod's shot ids), and the stand-in held at the script's position. Proposal: `dying` answer `{sequence_ticks = n, template = "beside"}` plus option `hide_layers` re-applied each frame while dying and an option `own_shots_only`. Today the scripts answer 450 ticks: the chest comes 7.5 s late, and Legion's death then shows its corpse layers and sinks | Cerberus | must |
| F1 | `hod.enemy_boss_start(e)`: the stand-in's +62 = 1 once (the boss music; Legion's fight code sets it, and it never runs under `instead`) | Cerberus | must |
| F2 | Enemy fields `on_floor` (+0x258), `wall_left` / `wall_right` (+0x260 / +0x264) for floor walkers: the bomber probes `hod.floor_push(x, y+2)` and `hod.wall(x +- 12, y - 16)` instead (probe offsets are guesses) | bomber | should |
| S2 | Shot fields `state` (+0x324), `wall_left` / `wall_right` (+0x23C / +0x240) for legion_body: the small worm picks fall/crawl frames by its fall speed and turns by `hod.wall(x +- 6, y - 4)` | small worm | should |
| S3 | `hod.shot_end(s, "die")`: legion_body state 2 (the death spray) instead of 4 (gone at once): the small worm's 20 s end | small worm | should |
| S4 | Per-shot think mode: the small-worm module carries both worms (template update wanted) and debris (own flight wanted); with `beside` the template's gravity and landing run under the debris and its velocity is overwritten after | small worm | should |
| D2 | Shot think on the Lightning Orb spell module (enemy-fired spell shots: marker at wrapper +0x170, template dllshotSoulFCzombi: its update, end by +0x320 past +0x32C) so the orbs can be learnable spell shots again | Cerberus | should |
| L1 | Mod Loader / cotmkit, before the first game test with SCRIPTED on: the Cerberus clone's slot-103 word patch points s103 at 0x87913F90 (the compiled bank-name override); in a plain clone that is Legion's attack state. The engine's `bank` option thunk covers s103 once the copy is given (after the constructor), so if the game reads s103 inside the constructor (plan open question 7) the patch must be left out in scripted mode | Cerberus | must check |

**Engine status (HoD proxy, 2026-11-30, offline only):** built: E1 `hod.enemy_sprite`, E2 (the proxy syncs the Bat's
sprite after an instead think and during a death sequence), E3 `hod.shot_sprite` (legion_body and zombie_soul), B1
(`dying` answers `{sequence_ticks = n, template = "beside"}`, option `own_shots_only` cuts the template's requests to
the enemy's preload lines' shots; `hide_layers` and `no_corpses` are applied around each frame), F1
`hod.enemy_boss_start`, F2 enemy fields `on_floor` / `wall_left` / `wall_right` (signed push-outs, non-zero = contact),
S2 shot fields `state` / `wall_left` / `wall_right`, S3 `hod.shot_end(s, "die")`, S4 `hod.shot_mode(s, mode)`, D2 (plan
part D2). `cerbs.lua` now answers `template = "beside"`. **Mod Loader side (done, late 2026-11-30):** `option <enemy> own_shots_only`
(behaviourmod.parse_enemies) and `option cerbs own_shots_only` in this behaviour.txt and `make_hodmods.cotm_behaviour`. **L1, settled by a static read:** s103 is read only by the stand-in's init
`822510C8`, which the constructor `82250B78` does not call, so the copy (given right after the constructor) answers
it with the bank thunk. But when no copy is given (an old proxy, the mod refused), the clone's own patched word points
s103 at Legion's attack state, which `822510C8` would call: in scripted mode the slot-103 word patch must be left out
of the Cerberus clone (cotmkit / moduleclone `DLL_Cerbs` words): **done** (moduleclone `"scripted_drop"`,
`clone_module(..., scripted=True)` from resrecipes when `cotmkit.SCRIPTED`). The scripts don't use F2/S2-S3 yet; the
worm soul uses S2's `state` and S4's `hod.shot_mode`.

Open questions the game test answers (the plan's §5 4, 6, 7, 8 and 9 apply to all three).
