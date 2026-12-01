# Inventory of primitives in DanaCrysalis's CVHDmods: Familiars and Catacombs

Source: `work/cvhdmods_dl/x/CVHDmods-main/mods/familiars/src` (2067 + 34 lines) and
`mods/catacombs/src` (Poison Worm, Skeleton Bomber, Cerberus, their shot / soul / spell modules; 3300 lines).
Line refs are `file:line` inside those folders. Short names: PW = poison_worm_module.cpp, PWS = poison_worm_shot_module.cpp,
PWSO = poison_worm_soul_module.cpp, SB = skeleton_bomber_module.cpp, SBS = skeleton_bomber_shot_module.cpp,
SBSO = skeleton_bomber_soul_module.cpp, CB = cerberus_module.cpp, CBS = cerberus_shot_module.cpp,
CBO = cerberus_orb_spell.h (+ cerberus_soul_module.cpp / cerberus_spell_module.cpp, 12 lines each),
FAM = familiars/src/alucard_familiar.cpp. "Engine" = our ENEMY_AI engine (docs/research/ENEMY_AI.md section 1;
language in tools/hodlib/enemyai.py).

Not readable here: FAM includes generated headers (`alucard_familiar_art.h`, `_balance.h`, `_audio.h`, `hurt_record_guest.h`,
`hod_guest.h`) that are not in the tree. Their constants (kGhostPowerL1, kSearchHorizontal, kBatItem..., cue names, frame numbers)
come from `mods/familiars/config/alucard_familiars.json` and `tools/alucard_familiars.py`, i.e. they are already data.

## 0. The big finding: the Catacombs mods are NOT hooks of exe functions

Two different architectures:

- **Catacombs = a DLC-style module per enemy/shot.** Dana makes a new module (DLL_Cm050 etc.) by rebasing an existing DLC module
  (the 8-bit Bat for Poison Worm and Skeleton Bomber, Legion's boss module for Cerberus, the R. Zombie soul module for souls,
  Legion's falling body for shots) with python tools (`modding/tools/*.py`, not in this tree), then **overrides the module's own
  vtable slots** with `REX_EXTERN(sub_XXXXXXXX)` strong symbols that call `__imp__sub_XXXXXXXX` (the original) before/after/instead.
  So every "hook" below is a slot of a cloned DLC module. This is exactly the slot our clones already override (our engine overrides
  slot 7 = think of the clone). Dana's modules sit on the SAME kind of object our clones sit on.
- **Familiars = real exe hooks through a hub** (`HOD_HOOK(hook, mod, order, fn)`, core/runtime/hod_hooks.h:40-70, hooks.json): the
  chain calls `next(ctx, base)` to run later handlers and the game's function. Hooks are on exe addresses.

## 1. Familiars (FAM)

### 1.1 Hooks (FAM:2060-2067; registered into the hub, list in core/hooks.json)

| Hook name | Address | Order | Handler | Next | What it does |
| --- | --- | --- | --- | --- | --- |
| kSpawnEvent | 8244CA98 (player spawn event, online carrier kind 11) | 20 | SpawnEventHandler FAM:1997 | before | If the event is the "SB""RO" tag for the Sword item and this machine is NOT the caster: start Sword Brothers on its copy of that player (FAM:1975-1985). |
| kColliderPrepare | 824823A0 (attack collider prepare phase) | 30 | ColliderPrepare FAM:2002 | instead, for tagged colliders (tag "FMLG" at +0x190) | Submit the familiar's attack rectangle to the collision manager (PrepareHit FAM:1730-1766). |
| kColliderAttack | 824827F0 (attack collider attack phase) | 20 | ColliderAttack FAM:2007 | instead, for tagged colliders | ResolveHit FAM:1771-1789: calls 823C4E00 once with the request id and a mask so resistances, damage numbers, kill credit and drops stay native. |
| kShapeRegister (observer, core) | 823C4C40 (shape registration, under collision lock) | 20 | HurtShapeFeed FAM:2015 | after (observer, result in) | Caches every enemy hurt box (kind 1 rect, 2 circle, 3 quad) with its call site and flags (ObserveHurtShape FAM:1903-1949). |
| kEnemyHp | 82246DF0 (enemy HP transaction) | 20 | EnemyHp FAM:2020 | around: reads HP (+152) before, calls next, reads after | If the attack was a "FMLG" collider and HP dropped: `Landed` (FAM:1953) queues soul steal, counts Brothers hits. |
| kPlayerUpdate | 8244FFF8 (player update, f1 = seconds) | 10 | PlayerUpdate FAM:2041 | before (next first, then own) | The whole familiar AI runs here: `Frame` FAM:1802. |
| kPlayerUpdate | same | core 5 | PublishHurtRecordHandler FAM:2047 | after | Writes a pointer to the guest hurt-box table into Nathan's player block (a cross-mod feed). |
| kOwnerDraw | 824476B8 (owner draw) | 40 | OwnerDraw FAM:2053 | after | Draws the familiar after Alucard's body (`Draw` FAM:1873). |

### 1.2 Game functions CALLED (address, purpose, args)

| Address | Purpose | Args / result | Where |
| --- | --- | --- | --- |
| 823D2648 | draw one sprite frame (the call everything visual goes through) | r3 sprite copy, r4 frame, r5/r6 x,y int, r7 flip (2 = mirror), r8 tint, r9 0 | FAM:1587 |
| 82239218 | positional sound by cue NAME | r3 name string, r4/r5 x,y, r6 1; returns -1 if unknown cue | FAM:399 |
| 82590680 / 82590878 | queue a sound bank file (XSB kind 1, XWB kind 2), then kick the loads | path string, kind | FAM:1421-1425 |
| 82223348 | game context getter; save model at +0x1018, inventory byte per item at +0x3E8 (copies = byte >> 4) | none | FAM:421 (CopiesOwned) |
| 824526D0 | player INT total | r3 owner; f1 result | FAM:432 |
| 825FC4B0 | heap allocate for a collider (828F57A4 = heap) | heap, 832 bytes | FAM:470 |
| 82481D60 | attack collider init (owner handle, type 12) | hit, 0, owner handle, 12 | FAM:475 |
| 82484180 | submit an attack area (rect at hit+0x1A0) | hit, area | FAM:516, 1758, 1762 |
| 823C4E00 | resolve a request against enemies | out buf, request, mask | FAM:1788 |
| 8244E268 | native HP recovery (green number, online record) | owner, f1 amount | FAM:535 |
| 8253D6D0 | soul-steal orb (flies from enemy to owner) | enemy handle, owner handle, &xy, 1, 0 | FAM:548 |
| 8244CA98 | spawn event announce (online) | owner, item, 11, 1, 0, 0, tag A, tag B | FAM:929 |
| 82487EF8 | skill factory (create Charlotte's Heal object) | kind 8, index 2, owner handle, &xy, 0, 0, level, 0 | FAM:1440 |
| 82533878 | spell power of a skill (fallback heal) | kind, index, handle, level | FAM:1449 |
| 82454000 | damage/heal number popup | owner, 0, -amount | FAM:1458 |
| 8244DCA0 | cure a status (the Remedy path) | owner, status 0-2, 0, f1 0 | FAM:1472 |
| vtable +328 of player component | "is status active" query | component, status | FAM:1386 |
| 821E10C0 | rectangle vtable constant (in dead code SubmitContactHit FAM:441, never called) | | |
| host memory | `SystemHeapAlloc` for scratch buffers | | FAM:97 |

### 1.3 Data read / written

| Object | Offset | Meaning | Where |
| --- | --- | --- | --- |
| owner (player entity) | +4 handle, +8 flags (bit 2 = player, 4 = enemy, 0x1A excluded), +0x2C body sprite, +0x924 player component, +0x930 "is local" (1), +0x938 player index, +0x8EC/+0x8F0 position x,y, +0x9C8 equipment table (word 13 = Enchanted slot item) | FAM:89, 1805, 1835 |
| player component | +0x250 facing (1 = left), +0x2C0 input block (word 0 = pad bits), +88 stats ptr, vtable at +0 (to tell Alucard / Nathan) | FAM:592, 947 |
| stats | +4 HP, +8 MP, +16 and +28 max HP parts | FAM:93, 935, 1398 |
| enemy | +8 flags (4 enemy), +23 dead byte, +0xC0 EnemyParam row (+0x50 name), +152 HP float, +4 handle | FAM:127, 135, 276 |
| sprite (192 bytes) | copied from Alucard's: +0x1C flip, +0x28/+0x2C scale, +0x30/+0x34/+0x38 euler (+0x38 = z rotation in radians), +0x50 opacity, +0x54/+0x55, +0x60 depth, +0x78 render list, +0x8C additive, +0xA0/+0xA4, +116/+118 | FAM:1562-1583 |
| collider (832 bytes) | +0x2C/+0x30 position, +0x1A0..+0x1AC rect, +0x110 damage, +0x114 repeat seconds, +0x9F repeat key byte, +0xB0 attack flags (2, 0x40, element 0x100 fire / 0x200 ice / 0x400 lightning), +0x190 tag, +0x194 contact target, +0x188 age, +0x18C status, +0xAC request id | FAM:486-507 |
| item checks | Ghost / Faerie / Bat / Demon / Sword in the Enchanted slot (FAM:1806-1809), copies owned 1-9 from save inventory (FAM:424), re-read every 60 ticks (FAM:1854) | |
| input | pad bits held / pressed: left 1, right 2, up 4, down 8, attack 0x20/0x40; Sword Brothers = down, down-fwd, fwd, up-fwd, up, down, X/Y within 30 ticks each (FAM:947-980) | |
| timers | tick accumulator `g->ticks` with a cap of 4 ticks per frame (FAM:1846-1870), cooldown ticks, cure/heal cooldowns in seconds (FAM:1488), counter-based attack delay (FAM:704), strike age counters | |

### 1.4 Actions grouped (familiars)

- **Spawn effect / projectile:** none as shots. The "projectile" is an attack rectangle at the familiar (Hit FAM:465). Heal spell object via skill factory (FAM:1440). Soul-steal orb via 8253D6D0 (FAM:548).
- **Damage:** one primitive: `Hit(owner, x, y, damage, half_w, half_h, element, contact_target, min_y, repeat_key)` (FAM:465-519). Damage = power from card count and INT (Power FAM:428: `p = L1 + (Lmax-L1)*(copies-1)/8; total = p + (p/64+0.25)*INT; floor, min 1`).
- **Heal:** Recover FAM:533 (soul steal), Faerie Heal (factory or direct HP write + popup, FAM:1430-1460).
- **Status:** cure poison/curse/stone (FAM:1469). No buffs.
- **Draw sprite frame:** DrawFrame FAM:1553 (copy body sprite, set frame, position, flip, opacity, additive, rotation, depth, tint) called per frame from the owner-draw hook. Variants: ghost + ring of 8 additive orbs (FAM:1894), bat flight loop table (FAM:1590), demon flap/spell frames (FAM:1698), sword + trail drawn as tinted quad strip by rewriting vertex data at packet+424 (FAM:1604-1661, the one place that edits GPU vertices), 64-copy wheel (FAM:1671), faerie body + wings from SotN step tables (FAM:1332-1369).
- **Sound:** SoundAt (FAM:391) about 14 distinct cue call sites: glass shards, swoosh, brothers shout, wing flap, sweep, slice/slash on a roll, spear names, bat screech, heal, cure, oh-no on death. Bank load FAM:1408.
- **Resource loading:** EnsureFamiliarSounds (FAM:1408); art appended to Alucard's sprite at build time (offline).
- **Animation change:** none through the game's sprite API; frame numbers are chosen per tick from own tables (BatFlightFrame, flap array, faerie StepAnim FAM:1338).
- **Movement:** own x,y per familiar (not a game entity): follow with bob (sin), steer with angle clamp and speed = distance/N, MoveToward, ease (smoothstep), lerp velocities, circle wheel spin, rush line-up. No collision with terrain.
- **Targeting:** FindTarget (FAM:268): nearest enemy from the cached hurt boxes inside a box around Alucard; nearest-shape mode, union-box mode, segment sweep (box clip, FAM:243), guard-bit penalty, immune-box tracker, FirstInApproach lane, AimPoint clamp. Needs the shape observer hook (FAM:1903).
- **Online sync:** the familiar runs on every machine for every Alucard (FAM:1802); damage/heal only on the owner machine (`+0x930 == 1`, FAM:539, 1464); Sword Brothers announced through the spawn-event carrier (FAM:922, 1975).
- **Resource spend:** MP cost write (FAM:940).

### 1.5 Control flow (familiars)

- State machines: Ghost 3 steps (follow 1, approach 2, cling 3, FAM:618-740); attackers Follow/Approach/Strike (FAM:322); Faerie Follow/Fly/Use/Rest (FAM:337, 1505-1537); Sword Brothers 8 steps (FAM:1029-1108); input combo 7 steps (FAM:962-979).
- Randomness: `Roll(n)` LCG for voice lines (FAM:405, 4 sites).
- Math: sin/cos table in 4096ths of a turn, atan2, hypot, sqrt, lerp, smoothstep, remainder for angle wrap, std::clamp (everywhere), segment-vs-box clipping.
- Per-entity maps: `familiars[6]` slot per owner handle (FAM:386, 411); seen-shape cache array (FAM:194); immune array (FAM:213); strike queue vectors.
- Entity loops: FreshShapes (FAM:215), FindTarget over all cached shapes, per-copy loop of 64 swords with per-enemy dedupe (FAM:1079), ReleaseStrikes queue with 2-tick spacing per enemy (FAM:995).
- Locks: `std::mutex` because enemies register shapes on other game threads.

## 2. Poison Worm (PW, PWS, PWSO)

### 2.1 Module / slot hooks

Parent and small worm share one module, DLL_Cm050 = 8-bit DLC Bat rebased to 0x89380000 (PW:1-4, 29). Bat object fields (PW:6-13):
+0x9C/+0xA0 player pos, +0xA4/+0xA8 own pos, +0xAC/+0xB0 velocity px/s (exe applies), +0x2B8 sprite request, +0x44C0 Bat state, +0x44D1..D3 hit flags, +0x1C8 shot list.

| Slot / export | Address | Handler | Next | What it does |
| --- | --- | --- | --- | --- |
| export 1 (factory) | 893913F0 | PW:581 | before | Records new object in `g_unloaded` (to queue shot preload) and in `g_new_children` if made by a parent's spawn. |
| slot 1 (shared empty fn) | 893917E0 | PW:598 | before | First call after factory: append a preload request (category 0xB id 0x4050) to the shot list so the game loads the shot DLL. Guard: only the first call per object (shared empty function, crashed Ch1 before). |
| slot 2 spawn setup | 893915A0 | PW:615 | before | Sets poison touch bit 0x4000 into attack attributes +0x1DC; reloads tuning file when the first worm of a stage appears; gives children gravity (GiveGravity PW:563). |
| slot 7 update | 893917E8 | PW:634 | instead while "normal"; before/after in other states | The whole parent or child AI (see below); on hit / dying the Bat's own code runs. |
| shot slot 4 (setup) | 85791AB8 | PWS:106 | before | Chooses worm vs debris vs explosion by the request marker +0x21C (2/3/4); sets crawl speed, draws. |
| shot slot 9 (update) | 85791D40 | PWS:140 | around | Lifetime cap, wall turn, draw by state; debris flight. |
| soul slot 9 | 85711D38 | PWSO:41 | around | State 0: shift spawn to Soma's hand, throw velocity, lifetime by soul level; after: crawl speed. |

### 2.2 Game functions called

| Address | Purpose | Args | Where |
| --- | --- | --- | --- |
| 8224C478 | spawn enemy by name (child worm; legacy path, off by default `shots=true`) | r3 name ptr, r4/r5 x,y, r6 facing, r7 1, r8 1 | PW:57, 241 |
| 8291D9F0 table | entity manager handle table (+0xAC begin, +0xB0 end, 16-byte entries {handle, object}) | | PW:170 |
| module globals 893B14A4 / 893B14A8 | the game's allocator and free for the module (r3 size / ptr) | | PW:268, 296 |
| 8291D8F4 | enemy manager list (cap 200 enemies, why shots are used) | | PW:424 |
| host `SystemHeapAlloc` | small worm EnemyParam row copy (96 bytes) | | PW:205 |

### 2.3 Data read / written

- Read: player pos +0x9C/+0xA0; own pos +0xA4/+0xA8; frame time f1; floor contact +0x258, walls +0x260/+0x264; foot point +0x4414; Bat state +0x44C0 and flags +0x44D1-3; attack power +0x1F0 and +0x1E0; owner +0x2C8 (+0x18 = owner id); EnemyParam row +0xC0.
- Written: velocity +0xAC/+0xB0; collision/gravity bytes +0x229, +0x268..+0x26B, floats +0x23C..+0x254, mask +0x44A0/+0x44A4; HP floats +0x98/+0x9C (PW:245); EnemyParam row pointer +0xC0 (no soul/drops/Compendium); sprite +0x00 anim, +0x1C apply, +0x10 speed, +0x28, +0x2B, +0x54, +0x30 facing (0 left, 2 right), +0x66, and a memcpy sprite +0x40 to +0xC4; attack attributes +0x1DC; shot request 60 bytes.
- Tuning: `poison_worm_tuning.txt` key=value, 25 keys (PW:131-168): already data.

### 2.4 Actions

- **Spawn projectile (shot request):** `ReleaseShot` PW:327 for 3 kinds: small worm (parent every burst; PW:403), chunk debris (3 per hit, every 6 ticks while dying; PW:352), explosion (PW:367). Request fields: +0x00/+0x04 x,y; +0x10 category 0xB; +0x14 id 0x4050; +0x18 variant (0/1 worm right/left, 2/3 chunk, 4 explosion); +0x24 power (attack*0.6); +0x28 attributes (0x40000042 | poison, or 0x40000000 harmless); +0x2C 5.0 (attack-ish); +0x30 0 (registry path); +0x34 65.536*18; +0x38 owner id. List growth with game allocator (PW:285).
- **Child enemy:** SpawnChild PW:230 (legacy, 1 site).
- **Damage:** poison on touch through attribute bit (PW:624) and on shot attributes (PW:273).
- **Draw / anim:** SetAnimation PW:469 (anim 0 hang, 1 fall, 2 crawl), SetFacing PW:486. Shot: Draw PWS:80 (show body layer, hide extra layers), SetAnim PWS:74.
- **Sound:** none.
- **Resource loading:** shot preload request (PW:606) once per object.
- **Movement:** parent creeps toward player x within +-32 of home, re-aiming every 2-4 s (PW:381-391); child: own gravity 600 px/s^2 capped at 240 (PW:506), floor contact lands it, "settle" eases to tile grid minus 8 (PW:516-524, 539-548), crawls at 9.375 px/s, turns at walls or when stuck 3 frames (PW:530-551). Debris: ballistic with own gravity 420 (PWS:56, 151).
- **Targeting:** player position given by the base. Parent releases when player below and near: dx <= 96, 0 < dy <= 156 (PW:396-398).
- **Death/hit handling:** hit absorbed so the parent stays hanging, spawns debris (PW:651-657); custom death 60 ticks: debris + explosion every 6 ticks, then the Bat's own death (PW:661-696).
- **Online sync:** none (own RNG per machine, `g_rng`).

### 2.5 Control flow

- State: parent {hanging, dying}; child phase {falling, crawling}; shot {fall, crawl, death}, debris {flight, explode}. Many are inside the Bat's state variable (+0x44C0) as guard.
- Timers: seconds counters (release, retarget, burst gap/pause, death_t, debris_t, explode_t); shot lifetime expiry list for cap 12 (PW:393, 399); `settle_frames`.
- Randomness: Uniform / coin flip 17 sites in PW, 3 in PWS (offsets, retarget time, direction, debris velocity, anim pick).
- Math: abs, clamp, ceil to tile grid, sin only in Cerberus (not here), power factors.
- Per-entity maps: `g_worms` keyed by object address (PW:117), `g_debris` in PWS:63, last-state map in PWS:173.
- Entity loops: LiveChildren (PW:222); handle-table lookup EntityOf (PW:170).

## 3. Skeleton Bomber (SB, SBS, SBSO)

### 3.1 Slot hooks

DLL_Cm007 = the Bat module again, rebased to 0x89400000: every address = worm's + 0x80000 (SB:3). Same four overrides: export 1 factory 894113F0 (SB:325, before, record), slot 1 894117E0 (SB:334, before, queue preload for category 0xB id 0x4007), slot 2 894115A0 (SB:349, before, GiveGravity + reset state), slot 7 894117E8 (SB:361, instead while alive and normal, else Bat's own: dying and non-zero Bat state call `__imp__` at SB:391, 396). Shot module 85991AB8 (SBS:57, before) and 85991D40 (SBS:79, instead if puppet). Soul module slot 9 85A11D38 (SBSO:48, instead; calls original only to end the shot) and slot 16 85A12038 (SBSO:137, instead for a flying bomb; "end now / hit").

### 3.2 Game functions called

- Terrain queries (SB:63-64, 97-113, SBSO:26): `823C2D80` floor push (x, y) -> px up out of floor (negative) or 0; `823C29C8` ceiling push; `823C2468` and `823C2720` wall queries; all with r5 = r6 = 0 (leftover r5/r6 crashed 823C29C8, CBO:91). Guard: stage pointer `*8291D918` non-null. A bomb explodes when ANY of those says solid near it.
- Module allocator / free globals 894314A4 / 894314A8 (SB:58), same as the worm.
- No exe spawn function.

### 3.3 Data

- Same Bat fields as the worm plus: +0x44D2 hit flag (turned into a 12-tick stun, SB:369-372), +0x44D3 dying (SB:366), +0x229 collision off on death (SB:376).
- Puppet table in guest memory: 32 rows x 32 bytes {float x, float y, u32 anim (0xFFFFFFFF = remove), u32 flags (bit 0 mirrored), float rotation, float xscale, float yscale}, allocated with the module allocator and aligned to 256 so the row number fits in the low byte of the request marker +0x18 (SB:151-204, SBS:6-8, 63).
- Shot object fields: +0x5C/+0x60 pos, +0x64/+0x68 velocity, +0x21C marker, +0x258 body sprite (+0x29 shown, +0x00 anim, +0x1C apply, +0x10 speed, +0x30 mirror, +0x38/+0x3C scale, +0x50 rotation), +0x268/+0x26C extra layer list (hidden), +0x324 state (4 = destroy).
- Soul bomb: wrapper object found by scanning the handle table for the entry whose +0x180 is this module object (CBO:113-123), wrapper +0xB8/+0xBC = "what I struck" (a change = hit; SBSO:82, 107-112), +0xA4 owner handle, +0x320 timer, +0x32C limit (pushed past limit to end the shot, SBSO:95), +0x324 direction, +0x204 soul level.

### 3.4 Actions

- **Spawn projectile:** `Spawn` SB:165 (one request + one puppet row per bomb; attributes 0x4000010A = fire; power = attack +0x1F0). 1 call site (Throw SB:232); explosion is the same row switching animation (SB:252). Soul: the cast shot IS the bomb (no spawn).
- **Damage:** fire attribute on the request; blast damage = boxes carried by the explosion frames (art side, 48 ticks).
- **Draw / anim:** SetAnimation SB:207 (0 walk, 1 throw, 2 death), SetFacing SB:220; bombs via rows (anim 0 bomb, 1 blast, mirrored when vx < 0).
- **Sound:** none implemented (comment `sound 0x18A` only, SB:250).
- **Resource loading:** shot preload request (SB:342).
- **Movement:** velocity +0xAC set to dir*15 px/s; vertical own gravity when no floor contact +0xB0 (SB:408); bomb ballistics per tick `x += vx; y += vy; vy += 0x16C1/65536` (SB:247); throw velocity formula from player distance (SB:227-231): `vx = dir * min(dx,160)/136` if facing player else random 0..1/16; `vy = -2 - 3*(dx+dy)/496` when player above.
- **Targeting:** player pos from base: walk toward/away within 48 px (SB:297-300), throw if |dx| <= 136 and |dy| <= 112 (SB:283).
- **Fixed-timestep accumulation:** `acc` with cap 4 ticks (SB:405): the whole AI runs at 60 Hz ticks regardless of frame time.

### 3.5 Control flow

- States: walk / throwing / stun / dying (SB:261-304); bomb: flying / blast / removed (SB:239-259).
- Timers (ticks): turn_t 30-40 or 10-15, throw_t 150-210 then /4 when no player, throw clock 36 ticks release at 21 (SB:270), stun 12, death 32, bomb life 360, blast 48.
- Randomness: Random(n) 6 sites (SB:282, 295, 299, 273, 230).
- Math: min/abs/clamp; fixed point constants from the ROM (0x16C1/65536).
- Per-entity: `g_bombers`, `g_tables`, `g_used` keyed by object address; per-bomber vector of bombs (up to 32 rows).
- Entity loops: for-bomb loop each tick.

## 4. Cerberus (CB, CBS, CBO, souls)

### 4.1 Slot hooks (boss module DLL_Cm068 = Legion's DLL_Region at 0x8BF00000, CB:1-22)

| Slot | Address | Handler | Next | What |
| --- | --- | --- | --- | --- |
| slot 1 | 8BF11A18 | CB:887 | before | Legion's preloads, then add requests for shot (0xB, 0x4068) and Lightning Orb spell shot (8, 26). |
| slot 2 setup | 8BF11B08 | CB:922 | before | Reset state; dump object for debugging. |
| slot 3 draw setup | 8BF12090 | CB:942 | before | Show layer 0, hide layers 1-30 (Legion's corpse shell). |
| slot 31 hit callback | 8BF13798 | CB:954 | before (own first) | Mark `hit` (wakes Cerberus). |
| slot 32 death callback | 8BF13810 | CB:966 | around | RemoveAll shots, mark dead, set the "broken" mask +0x44C4 |= 0x1FF so Legion goes to its core death (boss chest etc.). |
| slot 7 update | 8BF12548 | CB:989 | instead while alive; Legion's update + custom death after dying | Everything below. |
| slot 103 (voice bank name) | 8BF13F90 | CB:914 | instead | Returns the string address "VX_ENEMY_CERBERUS" so the game loads that bank. |
| shot slots 4 / 9 | 85811AB8 / 85811D40 | CBS:63, 85 | before / instead | Puppet follow row, as SBS. |
| soul slot 9 | 85891D38 | cerberus_soul_module.cpp:9 | around via CBO::Update | Lightning Orb cast as Soma's soul. |
| spell slot 9 | 85911D38 | cerberus_spell_module.cpp:21 | around via CBO::Update | Same for Charlotte's Lightning Orb (learningset 26). |

### 4.2 Game functions called

- 823C2D80 floor push, 823C29C8 ceiling push (CB:79-80, 162-170); stage pointer 8291D918.
- Module allocator / free 8BF31564 / 8BF31568 (CB:78): puppet table, request list, cue list, cue name strings.
- 82487EF8 skill factory (CBO:46, 205, `ResolveIndirectFunction`): bolt pieces as player shots (kind, id, owner handle, &xy, 1, 0, level, 0) owned by the caster.
- 8291D9F0 handle table scan (CBO:113-123).
- Sound: NO function call; a cue is queued by appending {name ptr, x, y} (12 bytes) to a vector at module object +0xFC (Dracula's way, CB:347-381).

### 4.3 Data

- Same base fields (+0x9C player, +0xA4 pos, +0xAC velocity, +0x1C8 request list); +0x2C8 exe object whose first 31 x 0x84-byte layers are Legion's sprite layers (+0x00 frame, +0x1C apply, +0x29 shown, +0x30 mirror 2, +0x38/+0x3C scale, +0x5C palette u16, +0x54, +0x2B, +0x28, +0x10); +0x44C4 corpse mask; +0xFC cue list; +0x1F0 / +0x1E0 attack values.
- Request attribute values (CB:93): harmless 0x40000000, beam 0x4000000A, lightning 0x4000040A.
- Tuning file `cerberus_tuning.txt` (4 keys, CB:237).

### 4.4 Actions

- **Spawn projectile / effect:** `Spawn` CB:283: 6 kinds of puppet shot (explosions for death, beam visual, 25 beam hit pieces, 4-variant bolt columns (chain-spawned every 32 px, CB:560-571), orb, flash). Each is one request + one table row. Orb and bolts are fired as category 8 id 26 so Charlotte's guard can absorb them (CB:90). Count of call sites: 405, 535, 541, 556, 578, 748.
- **Damage:** attributes only (0x4000000A, 0x4000040A). Beam = 25 invisible box shots 16 px apart along a line, moved every tick (CB:538-544).
- **Draw sprite / animation:** Cerberus body is layer 0 of the exe object; frame number written per tick from tables: walk 8 steps (16/10/10/12/16/10/10/12 ticks), rear 5 steps, aim frame index from head angle (31 frames), mouth open variants (CB:821-846); `SetAnimation` CB:848 (frame, +0x1C apply); rotation / scale of one layer (beam stretched by `beam_length / 64`, turned by atan2, CB:536-537); palette per attack (CB:703, 1112); death flicker via +0x29 show/hide with a shrinking period (CB:389-395, 1028).
- **Sound:** 7 cues (howl, leap, growl, land, laser, flare, death), call sites about 14 (CB:398, 657, 679, 684, 697, 728, 733, 734, 739, 755, 778, 783, 789, 606).
- **Resource loading:** two preload requests (CB:897-908); voice bank name via slot 103; sprite/audio built offline.
- **Movement / physics:** body is steered onto an own-simulated path: `vx = (target - current)/dt` each frame (CB:1099-1102); own gravity `0x2D82` leap and `0x16C1` walk-off (CB:53-54, 414-428); floor probe `FloorPush` stepping up to 24 px (CB:424); ceiling bump (CB:418); `LaserLedge` scans up in 4 px steps for the 2nd ledge (CB:433-445); `JumpTo` ballistic solve (CB:450-456, uses sqrt); arena clamps (kArena 180 / kWall 190); shake +-1 px on odd 2-tick (CB:662).
- **Targeting:** player pos (+0x9C) for facing, wake range (|dx| < 160, |dy| < 160, or a hit, CB:635), leap aim `atan2(py - y, px - x)` clamped to up-forward cone (CB:674-677), orb/bolt placement.
- **Online sync:** none.

### 4.5 Control flow

- State machine: `Mode {Sleep, WalkLoop, Pick, Laser, Orbs, Dead}` x numeric `step` (CB:75, 626-810). Counts: Sleep 1 step, WalkLoop 7 steps, Pick 4, Laser 13, Orbs 5. Transitions by tick counter `c.t >= N`, by event (airborne landed `Airborne()` returns true), by predicate (`OnFloor`), by random coin.
- Attack picker (CB:507-512): table of which attacks were used, "other attack not yet used" rule.
- Orb sub-machine (CB:581-623): 5 phases with sine bob (`wave += 0x217`), timed flare, bolt every 12 ticks.
- Timers: all in 60 Hz ticks; `acc` fixed-timestep accumulator capped at 4 (CB:1079-1081); `row_cool` 30-tick reuse cooldown per table row (CB:278, 628).
- Randomness: Random(n) 10 sites (mouth open 1/128, coin flips, boom positions, bolt flips), `std::shuffle` for bolt frame order (CB:555).
- Math: sin, cos, atan2 (Mouth CB:481-486 rotating a local offset by the head angle, Beam CB:528-531), sqrt (JumpTo), clamp, copysign; 16.16 fixed point constants converted at compile time; angle units 0x10000 = 360.
- Per-entity: `g_cerbs` by object address (CB:138); the table with 64 rows; per-orb structs; bolt vector with chain spawn.
- Entity-table loops: row scans for a free row (CB:299), RemoveAll loops, filter of the request list on death (CB:1014-1022: memmove to drop Legion's own corpse shots, the one place that edits the engine's shot queue after the fact).

### 4.6 Player-side spells (CBO, SBSO, PWSO)

- Cerberus Lightning Orb (Soma soul 117 / Charlotte learn 26, CBO:1-351): cast shot becomes the orb (phases: rise to 112 px or under a ceiling, swell 5 ticks, sway and rain bolts every 12 ticks for 90 + 10*level ticks, shrink 24); each bolt piece = new shot via skill factory every 32 px until floor or 12 pieces (CBO:188-217). Shot objects live in `g_shots`; shots are matched to their wrapper by handle (CBO:124-141). An enemy-fired copy (flags +0x08 bit 0x10) follows the boss's row instead (CBO:179-185, 259-267).
- Bomb soul (SBSO): lobbed from the hand, gravity, explodes on first enemy hit (wrapper +0xB8/+0xBC changed) or terrain (4 queries at +-4 px), blast 48 ticks, then ends the template shot.
- Worm soul (PWSO): thrown with initial velocity, template does terrain; crawl speed override.

## 5. Primitives, counts and data-friendliness

Counts = distinct call sites or distinct uses in the code read (rough: I counted by reading, not by tool).

| # | Primitive | Where (count) | Declarative fit |
| --- | --- | --- | --- |
| P1 | Fire a projectile through the enemy's shot-request list (60-byte request: pos, category/id, variant, power, attributes, owner) | PW 3 kinds / 3 sites, SB 1, CB 6 (10 total) | Event -> action entry: `shoot NAME at DX,DY variant V power P attrs A`. Needs the shot-name list to grow (our SHOTS has 9 names; Dana's use new ids 0x4050, 0x4007, 0x4068 from his own shot modules) and a variant argument. |
| P2 | "Puppet" projectile: shot whose position and frame are written every frame by the owner (position table row) | SB 1 (bomb), CB 6 kinds, 3 shot modules | **Needs loops/state.** Cleanest data form: a projectile carries its own tiny script (velocity, gravity, terrain test, timers, frame list, on-hit / on-terrain / on-timeout events) and the engine ticks it. Then no puppet table is needed. |
| P3 | Spawn a child enemy by name (8224C478) | PW 1 (legacy, cap 200) | Event -> action; our engine refuses it today (ENEMY_AI.md section 1 `spawn`), and Dana already replaced it with shots for the same reason. |
| P4 | Skill-factory spawn of a player-owned shot (Heal object, bolt pieces) | FAM 1, CBO 1 (+ chain) | Event -> action if the factory is exposed as `cast KIND ID at X,Y level L`. Chain spawn (bolt every 32 px) needs a loop or a recursive child script. |
| P5 | Damage by native attack rectangle owned by the player, with element, repeat key, contact target | FAM 1 (Hit; 9 call sites incl. swords) | Fits as `strike AREA owner element power repeat_key`; the targeting that chooses WHERE is the hard part (P13). Collider construction in guest memory (FAM:465-519) cannot be data: it must stay a built-in engine primitive. |
| P6 | Damage attributes on a shot / body (poison 0x4000, fire 0x10A, lightning 0x40A, harmless) | PW 2, SB 1, CB 3 | Pure constants: data-friendly (`attrs: poison`). |
| P7 | Heal HP (native recover + popup), cure status, spend MP | FAM 4 (Recover, FaerieHeal, cure, MP) | Event -> action (`heal N`, `cure poison`, `spend mp N`). Online rule "only on the owner's machine" must be built into the primitive. |
| P8 | Read player/stat/item state: HP, MP, max HP, status active, item in slot, copies owned, INT | FAM about 12 reads | Sensors / conditions: data-friendly if the sensor list grows (equipment slot, copies owned, status, INT). |
| P9 | Draw a sprite frame at world x,y with flip, opacity, additive, rotation, depth, tint (a draw call per frame) | FAM about 10 draw sites (ghost, ring of 8, bat, demon, sword, trail, wheel of 64, faerie body + wings) | Fits as a declarative `sprite` entity: frame list, loop, position expression, flags. The trail (writes GPU vertices) is **impossible as data** without a dedicated `ribbon` primitive. |
| P10 | Set the enemy's own animation / frame / facing / palette / layer visibility / scale / rotation | PW 2 anims, SB 3, CB about 30 frames + layers; PWS 3, SBS, CBS | `anim N`, `face` fit. Frame-by-frame animation from tables, aim frame from angle, layer hide, palette, rotation and scale need `frame EXPR`, `rotate`, `scale`, `palette`, `layer on/off`. |
| P11 | Sound by cue name at a position; load a sound bank | FAM 14 cues, CB 14 sites / 7 cues, bank load 2 | Event -> action (`sound NAME`). Bank names must be declared in the package (data). Cheap. |
| P12 | Resource preload of the shot DLL / bank (request appended in slot 1) | PW 1, SB 1, CB 2, FAM 1 | Not an action: derive it automatically from the shot names the data uses. |
| P13 | Targeting: nearest enemy by hurt boxes, guard-box penalty, immune tracking, sweep, lane, aim point clamp | FAM about 10 queries | **Needs loops/state and a new native query** (`nearest_enemy(box, filter)` with a cache fed by the 823C4C40 observer). The heuristics (guard bit, immune 8 s, union box) are engine behaviour, not markup. |
| P14 | Player position sensor (+0x9C/+0xA0) and distance tests | PW 3, SB 5, CB 6 | Covered by sensors (`distance`, `dx`, `dy`). |
| P15 | Set velocity (px/s), gravity, contact flags | all enemies | Engine has `move`, `gravity`, `walls`, `jump`; lacks an explicit vertical speed, a velocity-from-expression, and "move to point". Dana sets `v = (target - pos)/dt` for puppets; a `goto_xy` for scripted entities is needed. |
| P16 | Terrain probes: floor push, ceiling push, wall (4 exe functions) | SB 4 per bomb tick, CB about 12, CBO 3 | Fits as boolean sensors `solid_at(dx,dy)`, `floor_below(dx,dy)`, `ceiling_above`: engine already calls the same exe services (ENEMY_AI.md section 1 wall_ahead / ledge_ahead). Needs arguments (offsets). |
| P17 | Own gravity integration, ballistic jump solve, easing | PW 2, SB 2, CB 5 | Needs expressions (`vy = vy + g`, `sqrt`, `lerp`). `jump H` covers only upward jumps from the ground; `JumpTo` (aim landing on a ledge) is not covered. |
| P18 | Random: ints, floats, coin flips, shuffles, LCG | PW 20, SB 6, CB 10, FAM 4 | Expression function: `random(a,b)`, `chance(p)` exist; `shuffle` (bolt frame order) does not (replace by `random` per frame). |
| P19 | Math: sin, cos, atan2, sqrt, hypot, lerp, smoothstep, clamp, min/max, floor | everywhere (CB, FAM heavy) | Needs expressions; engine has `abs min max` only. Add `sin cos atan2 sqrt lerp clamp floor`. |
| P20 | Timers and cooldowns in ticks/seconds; fixed-timestep substepping | PW 8, SB 7, CB 6, FAM 8 | `wait`, `every`, `time_in_state` exist. Per-entity timers need variables (engine has 32 vars) and an explicit `tick_rate 60`; Dana runs ROM logic at exactly 60 Hz with accumulator capped at 4; our engine runs per frame with `dt`. |
| P21 | State machines with numeric sub-steps | PW 2-3, SB 3, CB 30 steps, FAM 6 machines | Fits `state` blocks (engine has 32 states). Cerberus alone has 30 steps: fits if state count and var count are raised or sub-states nested. |
| P22 | Hit / death events: slot 31/32 callbacks, +0x44D2/+0x44D3 flags, HP-loss observer | PW 2, SB 2, CB 2, FAM 1 (EnemyHp) | **Missing events:** `on_hit`, `on_death`, `on_damage_dealt`. Engine has `hp` sensor and dying state (rests). Needs event entries, the "absorb the hit" and "custom death then base death" controls. |
| P23 | Per-entity state map keyed by object address; tables of children | PW, SB, CB, FAM (5 maps) | Free in an interpreter (VM state per object already exists, ENEMY_AI.md section 1). Not an action. |
| P24 | Entity-table loops (live children count, free-row search, handle table scans, shape cache loops, 64-sword wheel loop) | PW 1, SB 1, CB 4, CBO 1, FAM 6 | Needs loops (`while` exists) plus a sensor like `count(shots_of_mine)` / `children_alive`. Handle-table scans are implementation detail. |
| P25 | Online: local vs remote machine, announce event, damage only on owner | FAM 4 | Primitives with built-in rules (`local_only` flag on heal / strike; `announce` implicit for scripted casts). Not for the data author to write. |
| P26 | Input read: pad bits, edge detection, combo recognizer | FAM 1 (7-step combo) | Event/condition (`input_combo [down, down+fwd, fwd, up+fwd, up, down, attack] within 30`): small recognizer primitive, then data. |
| P27 | Raw memory pokes into engine objects: EnemyParam row copy (drops/soul/Compendium off), terrain mask and sensor floats (GiveGravity), +0x229 collision, layer lists, vertex rewriting, shot-queue filtering, vtable slot 103 patch | PW 3, SB 2, CB 5, FAM 1 | **Seems impossible as data**; must become named engine options (`no_drops`, `floor_walker preset`, `harmless shot`, `hide_layers`, `bank NAME`). Needs engine support, not markup. |
| P28 | Tuning file (key=value text) | PW 25 keys, CB 4 keys, FAM config JSON | Already data. |

### 5.1 Short answers

- Plain event -> condition -> action entries cover: P1 (with a projectile catalog), P6, P7, P10 basics, P11, P14, P25 (hidden in primitives), P28.
- Needs expressions: P8, P15, P17, P19, P20 (arithmetic, trig, sqrt, lerp, clamp).
- Needs loops and state: P2, P13, P21, P24, and anything that runs an object each tick: **a scripted projectile entity** is the single biggest missing concept (bomb, blast, beam pieces, bolts, orbs, debris, worm).
- Seems impossible as data: P27 (engine internals), the sword trail ribbon (vertex writes), collider construction (P5), the observer-fed hurt-box cache for targeting (P13).

## 6. Per enemy: what the ENEMY_AI engine already covers (bindings table, ENEMY_AI.md section 1)

Engine sensors: distance/dx/dy(player|home), facing_player, on_ground, wall_ahead, ledge_ahead, hp, hp_percent, time_in_state, anim_done, players. Actions: move (stop, toward, away, forward, home, patrol, fly toward, hover), gravity on/off, walls on/off, leash R, face, turn, jump H, anim N, attack N / attack own, shoot NAME speed angle (names from a fixed SHOTS table, max 3 a frame and 8 a second), say, wait, every, state/goto, vars, if/while, random/chance/abs/min/max. Not offered: spawn (refused), sound, set velocity directly, set position, set frame/palette/scale/rotation, hit/death events, custom projectile scripts, terrain queries with arguments, input.

### 6.1 Poison Worm

| Behaviour | Covered? | Missing binding |
| --- | --- | --- |
| Hang (anim 0), no gravity | yes: `gravity off`, `anim 0` | none |
| Creep toward player x within +-32 of home, retarget 2-4 s | mostly: `move toward player 0.125`, `leash 32`, `every random(2,4)`; the "re-aim" can use `face`/`move forward` with a variable | `every EXPR` with a random expression is OK (every takes an expression); speeds are px/frame in the language, creep 0.125 px/frame is allowed |
| Release small worms when player in dx<=96, 0<dy<=156, bursts of 4 at 20-40 frame gaps then 210 frames pause, cap 12 alive | partly: condition via `dx(player)`/`dy(player)` and variables for burst, timers via `wait` | **a shot name for the worm** (new id 0x4050, a shot module with crawl behaviour), **shot variant + position offset + poison attribute**, **cap on live shots** (`alive(shot)` count sensor). Engine caps at 8 shots in 60 frames: a worm burst of 4 per 210 frames fits |
| Small worm AI (fall, land, crawl, turn at walls, lifetime 20 s) | no: it is a shot-module behaviour | **scripted projectile** (gravity, floor probe, crawl, wall turn, lifetime) |
| Hit: absorb and throw debris chunks | no | **on_hit event**, shots with variants (chunk, explosion) |
| Death: 60 ticks of debris + explosion every 6, then base death | no | **on_death event + timed death script before base death** |
| Poison on touch | no | attack attribute binding (`touch_effect poison`) |
| No drops / soul / Compendium for small worms | no | `no_drops` option on shot-spawned entities (engine detail) |

### 6.2 Skeleton Bomber

| Behaviour | Covered? | Missing binding |
| --- | --- | --- |
| Walk 0.25 px/tick, turn timer 30-40 or 10-15 depending on toward/away and 48 px, wall turn | yes: `move forward`, `turn`, `wall_ahead`, `every random(...)`, `distance(player)` | none (tick vs second units: conversion only) |
| Throw timer 150-210 ticks, quartered when player not in range; stop, face player, 36-tick throw animation, release at tick 21 | yes: states, `wait`, `anim 1`, `face player`, `distance` conditions on dx/dy | none |
| Bomb velocity from player distance and height (`vx = dx/136`, `vy = -2 - 3(dx+dy)/496`) | partially: `shoot "bomb" speed S angle A` takes speed/angle, not vx/vy; formula can be converted to speed/angle with trig | **expressions with sqrt/atan2** and a shot with gravity: **scripted projectile** (bomb: gravity 0x16C1, explode on terrain/enemy, 48-tick blast with growing hitboxes, 6 s timeout) |
| Hit stun 12 ticks | no | **on_hit event** (and `stun`) |
| Death anim 2 for 32 ticks then base death; kill bombs in air | no | **on_death event** |
| Floor walker (GiveGravity) | engine has `gravity on`/`walls on` on bases with a box | none, but the base (Bat clone) has no box of its own: engine builds one (FLY_BOX); fine |
| Fire attribute on bomb | no | attribute binding |
| Soma soul bomb | not an enemy | needs the scripted projectile + player-side spell (hit detection through wrapper +0xB8/+0xBC) |

### 6.3 Cerberus

| Behaviour | Covered? | Missing binding |
| --- | --- | --- |
| Sleep, wake at 160 px or on hit | partly: `distance(player)`, `hp` change as hit proxy | **on_hit** (engine can approximate with `hp` change in a variable) |
| Walk loop 8 walk frames (16/10/10/12/16/10/10/12 ticks), only on stepping frames, turn at arena ends, random mouth open | partly: `anim`, `move`, `leash` (arena clamp) | **frame EXPR / frame sequence with per-step ticks** (walk only on some frames); engine plays whole animations only |
| Walk off ledges, fall (gravity 0x16C1), land on ledges, leap with ballistic aim at player (atan2, speed 8 px/tick, cone) | partly: `ledge_ahead`, `gravity on`, `jump H` | **velocity set from angle** (vx, vy), `JumpTo` landing target, cone clamp: expressions with atan2/cos/sin; **ledge-aware landing** (floor push already available to the engine) |
| Rear-up howl (5 steps), pick next attack with "not yet used" rule, palette per attack | partly: states, variables (array-like with 3 vars) | **frame sequence**, **palette**, sound |
| Laser attack: leap to second ledge, aim head 31 frames, charge, sweep, thin out | no | **ledge scan sensor** (`LaserLedge`), **rotate/scale a layer**, **scripted beam entity** (visual + 25 box pieces every 16 px along an angle), mouth anchor point computed from the head angle |
| Orbs: 2 orbs launched, rise, bob (sine), flare, bolts rain every 12 ticks, 360-tick life, bolts chain down every 32 px | no | **scripted projectile entities** with children and chain spawn; **sin**; fired as Lightning Orb spell category (8, 26) so Charlotte's guard catches them (engine SHOTS lacks this id) |
| Shake +-1 px | no | `offset x` binding on the sprite (or position nudge) |
| 7 voice cues + voice bank | no | **sound NAME**, bank declaration |
| Custom death: 450-tick sequence (howl, flash palette every other 2 ticks, 2 booms every 4 ticks, flicker with shrinking period), then Legion's core death (chest) | no | **on_death script + visibility toggle + flash + sound**, plus "then run base death" |
| Drop Legion's corpse shell, hide layers 1-30 | no | engine-internal for that base (clone could not have the shell at all) |

### 6.4 Summary of missing bindings for enemies (ordered by how many behaviours need them)

1. Scripted projectile entity (own per-tick script; position, gravity, terrain test, timers, frames, on-hit/terrain/timeout events, spawn children): bomb, blast, worm, chunk, explosion, beam, bolt, orb, flash (9 of the ~14 projectile kinds).
2. on_hit / on_death events with control of the base's behaviour (absorb, delay death): 3 enemies.
3. Expressions with trig / sqrt / lerp / clamp / atan2.
4. `sound NAME` and sound bank declaration.
5. Sprite control: `frame EXPR` or frame list with ticks, `palette`, `rotate`, `scale`, layer hide, offset.
6. Velocity set directly (vx, vy), `goto_xy`, angle-based throw, ledge scan, terrain sensors with offsets.
7. Shot catalog growth: own shot ids with variant, power factor, attribute (poison / fire / lightning / harmless), spell category (8, 26) option; live-shot count sensor.
8. Tick-based timing helper (60 Hz fixed step) or conversion of ROM tick numbers to seconds.

## 7. Summary table

| Primitive | Count (sites / kinds) | Data-friendly? | Covered by ENEMY_AI engine? (enemies only) |
| --- | --- | --- | --- |
| P1 fire projectile (shot request) | 10 sites, 3 mods | yes (event -> action), needs catalog + variant | Partly: `shoot NAME speed angle` with 9 fixed names; no variant, power, attribute, offset |
| P2 puppet / scripted projectile | 1 + 6 kinds, 3 shot modules | needs loops/state (own script) | No |
| P3 spawn child enemy | 1 (legacy) | yes | No (refused on purpose; shots instead) |
| P4 skill-factory player shot | 2 (+ chain) | yes, chain needs loop | No |
| P5 native attack rectangle (player-owned) | 1 function, 9 uses | partly; collider build is engine code | No (not an enemy thing) |
| P6 damage attributes (poison, fire, lightning, harmless) | 6 | yes | No |
| P7 heal / cure / spend MP | 4 | yes | No (enemies don't) |
| P8 read player/stat/item/status | about 12 | yes (sensors) | Partly: `hp`, `players`; no equipment/status/MP |
| P9 draw sprite frame with flags | about 10 sites | yes with a sprite entity; trail ribbon is not | No (clone's own sprite only) |
| P10 anim / frame / facing / palette / layers / rotation / scale | about 45 uses | partly (anim, face yes; the rest need new bindings) | Partly: `anim`, `face`, `turn`, `attack`; nothing else |
| P11 sound cue / bank load | about 30 sites, 7 + 14 cues | yes | No |
| P12 preload shot / bank | 5 | yes (derive from data) | Automatic for SHOTS (the install queues them), not for new ids |
| P13 nearest-enemy targeting | about 10 | needs loops/state + native query; heuristics stay in engine | No (enemies target players; `distance(player)` only) |
| P14 player position / distance | 14 | yes | Yes (`distance`, `dx`, `dy`, `facing_player`) |
| P15 velocity, gravity, move-to-point | all enemies | partly | Partly (`move`, `gravity`, `walls`, `jump`, `leash`); no vx/vy, no move-to-point |
| P16 terrain probes (floor, ceiling, wall with offsets) | about 20 | yes (sensors with args) | Partly (`wall_ahead`, `ledge_ahead`, `on_ground`; no offsets, no ceiling) |
| P17 own gravity / ballistic / easing | 9 | needs expressions | Partly (`jump H`, `gravity`) |
| P18 randomness | 40 | yes (functions) | Yes (`random`, `chance`); `shuffle` no |
| P19 math (trig, sqrt, lerp, clamp) | everywhere | needs expressions | Partly (`abs min max` only) |
| P20 timers / tick accumulator | 29 | yes (`wait`, `every`, vars) | Yes (`wait`, `every`, `time_in_state`, 32 vars) |
| P21 state machines | 12 machines, up to 30 steps | yes if state limit raised | Yes (32 states) |
| P22 hit / death events | 7 | needs new events | No |
| P23 per-entity state | 5 maps | free | Yes (VM state per object) |
| P24 entity-table loops | 14 | needs loops + count sensors | Partly (`while`; no `alive(shot)` count) |
| P25 online (local-only damage, announce) | 4 | built into primitives | Not applicable (shots / clones run native) |
| P26 input combos | 1 (7 steps) | small recognizer then data | No (not an enemy thing) |
| P27 raw memory pokes (EnemyParam row, terrain mask, layer lists, vertex rewrite, vtable patch) | 11 | impossible as data; make named engine options | No (clones are made by the install tools instead) |
| P28 tuning values | 29 keys + JSON | already data | n/a |

Takeaway: Dana's Catacombs enemies are a state machine + a few timers + shots; about 60 percent of the behaviour is already expressible in our language (states, timers, random, distance, shoot, anim). The missing 40 percent is concentrated in five engine features: a scripted projectile entity, hit/death events, a bigger expression library (trig, sqrt), sound, and sprite/frame control. Familiars are a different class (player-side, per-player, draw hooks, native attack rectangles, enemy hurt-box targeting) and need engine primitives (`strike`, `nearest_enemy`, `draw_sprite`, `sound`, `heal`) rather than just markup.
