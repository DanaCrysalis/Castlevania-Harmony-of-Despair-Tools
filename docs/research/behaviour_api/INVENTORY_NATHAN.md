# Inventory of primitives: Nathan Graves (DanaCrysalis, CVHDmods mods/nathan)

Source read in full: mods/nathan/src/*.{h,cpp} (12 files, 2,791 lines) plus config/*.json.
Paths below are relative to mods/nathan/src unless stated. "G" = guest memory (big-endian, base+addr).
Not in src but used: generated headers (nathan_dss_balance.h, nathan_dss_assets.h, nathan_all_dss_assets.h,
nathan_salamander_assets.h, nathan_uranus_assets.h, nathan_card_swap_assets.h, nathan_tackle_assets.h,
nathan_dss_menu.h) produced by tools/*.py from config/*.json and the CotM ROM; core hurt_record_guest.h; hod_hooks.h.
So the per-pair numeric tables are ALREADY data (JSON -> generated C++ arrays); only behaviour is code.

## 1. Hooks, overrides, calls

### 1a. Module overrides (nathan_dss.cpp; REX_EXTERN, original via __imp__sub_X). Nathan = Simon's module rebased to 0x836C0000. 16 overrides
| Addr | Line | Purpose | Handler does |
|---|---|---|---|
| 836D4638 | 99 | Martial-art command query (vtable 268) | cmd 0 -> writes kTackleArt/type 10 (Martial Art) instead of Simon's VK shot |
| 836D16C8 | 106 | state 37 enter | Nathan row only: BeginTackle (spend MP, set motion 193, sound 105) |
| 836D17A8 | 112 | state 37 update | UpdateTackle (windup/dash/brake velocity, spawn one collider) |
| 836D18B8 | 118 | state 37 exit | clears tackle state, then original |
| 836D0000 | 124 | player factory/ctor | allocs kSize=8192 (not Simon's 844), calls base ctor 836D1948, zeroes DSS/summon/progress/projectile/net blocks, sets vtable 836C28E8 |
| 836D00F8 | 144 | level/life init | resets all blocks, DSS off, raises MP regen at stats+0x2C by (kMpRegenPerSecond - const@836C1DCC) |
| 836D11B8 | 157 | motion-table setter | stores table ptr in DssState, Animations() |
| 836D1FC8 | 164 | PER-FRAME player update (the hub of everything) | see 1d |
| 836DBEF8 | 252 | whip swing start (motions 187..190) | pays swing MP, spawns SwingProjectile, Mercury+Unicorn heal 1% maxHP, swing sound, announce |
| 836DC9A0, 836D7C50 | 282, 286 | the only readers of boots speed fields | DssSpeedScope: temp raise stats+388 (boots) / +392 (penalty) around the call, restore after |
| 836D3670 | 291 | STR getter | Venus: floor(STR*percent/100); Mercury: STR*strengthMult*PairDamage |
| 836D36B8 | 304 | INT getter | Venus+Mandragora(6): *1.25 bonus-only |
| 836D3790 | 311 | LCK getter | Venus+attr2: *1.25 |
| 836D1358 | 321 | bank-path getter | returns player+952/984 (own sound-bank names, set in InitSounds, audio.h:241) |
| 836D1378 | 326 | voice callback | returns 0 (suppress Simon voices) |
Module functions CALLED directly: sub_836DC760, sub_836DC8B0 (Simon's slide-interrupt checks; tackle_guest.h:195,198), __imp__836D1948.

### 1b. Exe overrides (nathan_dss_damage.cpp; each starts HOD_PASS_IF_OFF(kNathan,...)). 17 overrides
| Addr | Line | Purpose | Handler |
|---|---|---|---|
| 8245BCA8 | 128 | heart pickup scope | sets thread-local heart_owner |
| 8244E3C8 | 134 | MP gain | in heart scope, Venus+Manticore(5): amount*2 |
| 8246C408 | 148 | weapon flag getter (whip hit) | stores hit obj, ORs element bits (r3|=element) for a paid Mercury swing |
| 82412880 | 187 | Character Select portrait draw | scopes alternate palette for row 12 |
| 823D7170 | 204 | sprite palette lookup (menus) | match sprite hash 854D90C4 ("p_nathan"), palette byte 7 -> 96 |
| 824699B8, 82469D18 | 448, 453 | weapon anim start / collision query | WeaponScope: finds owner Nathan |
| 823D31C8, 823D4098 | 458, 463 | clip index (r4) | WeaponClip: clip = 2+attr*3+pose (Mars/Skeleton: 32) |
| 8246F5C0 | 469 | whip hit refresh | copies hit+364 damage into player+1028, RefreshWhip |
| 823C90C0 | 486 | item description text id | remaps attribute-card text per equipped action |
| 823E4AB0 | 508 | menu footer ("LV n / MP n") | writes pair level + pair MP into footer cells |
| 82484918 | 605 | collision contact callback | Pluto+Unicorn: skip; mark pool projectile hit (MarkProjectileHit); Uranus+Unicorn: heal once per target |
| 823ED2E0 | 702 | Martial Arts menu page | writes input-row text ("345"+button glyph) into widgets via vtable call |
| 8245D008 | 724 | subweapon mastery award | Pluto+Mandragora: +20% of delta with carry |
| 8246D8E8 | 744 | subweapon row lookup (70-byte rows) | Pluto+Manticore: copy of row with cost halved at +14/+15 |
| 823D2648 | 273 | OPD frame DRAW (the big one) | replaces body frame; draws extra sprite layers (effects, summon, projectiles, shadow echo, cards) |
Exe overrides count = 17 incl. 823D2648 (lines 128..606, 702, 724, 744, 273).

### 1c. Shared hub chain handlers (HOD_HOOK, damage.cpp:766-773)
kSpawnEvent(10) -> ReceiveNathanEvent (:34) online queue; kColliderPrepare(10) -> PrepareSummonParticle (:45);
kColliderAttack(30) -> ColliderAttack (:536) tackle/projectile/particle collider drive; kOwnerDraw(10) -> OwnerDraw (:175);
kPhysicalDefense(10) (:84) DEF*mult for Venus/Pluto; kStatusSummary(10) (:99) status-screen stats;
kIncomingDamage(20) (:660) damage reduction/immunity/heal; kAttackValue(20) (:647) *AttackBonus.

### 1d. Per-frame update order (nathan_dss.cpp:164-250), i.e. the "script" the engine would run
1 GrantTackle (local only) -> 2 read buttons from input obj -> 3 (copy: ReceiveEvents) -> 4 CardSwapInput -> 5 s.Select(action,attr)
-> 6 s.Frame (RB edge toggles DSS, MP gate, cast timer) -> 7 timed MP drain -> 8 Direct cast (Apollo/Pluto-0) on RB edge ->
9 hold_time -> 10 summon begin/update (Uranus) -> 11 SaturnShot -> 12 Save + Animations (rewrite motion table 268x8 bytes)
-> 13 mask RB/Y/dirs out of native input -> 14 AdjustDssInput (Mars-wind charge, Skeleton single-press) -> 15 call ORIGINAL Simon update
-> 16 AdditionalSubweapon (Pluto-Serpent) -> 17 AnchorSummon -> 18 ProgressFrame -> 19 RefreshWhip -> 20 AllDssFrame ->
21 UpdateProjectiles -> 22 FrameSounds -> 23 restore input -> 24 AnnounceFrame (net).

### 1e. Game functions CALLED (guest, via ResolveIndirectFunction or __imp__)
| Addr | Purpose (as Dana comments) | File:line |
|---|---|---|
| 8244CA98 | spawn event; used as replicate-only network event (kind 11 sub 1, tag "NA""TH") | dss.cpp:27 |
| 823C2340 | point-vs-stage solid query (x,y ints) | projectiles:285 |
| 82223348 | GameData singleton (+0x1018 save model, +0xFB8 mode) | card_swap:19, damage:579 |
| 823C98B0 / 823C96C8 | item usable by character 12 / item->equipment slot class | card_swap:32,34 |
| 8245CCE8 | local player entity handle | damage:103 |
| 825FC4B0 | heap alloc (heap ptr @828F57A4) for collider | uranus:107 |
| 82481D60 | attack-collider constructor (owner entity +4, kind 12) | uranus:111 |
| 82484180 | submit collider rectangle (req) | damage:74,570 |
| 823C4E00 | collision resolve/probe (flag 0x40000000 = probe only; masks 3/12/15/0x20|2) | damage:583,595 |
| 824823A0 / 824827F0 / 825F4170 | collider update phase / attack-resolution / no-op, written into the per-instance vtable copy | uranus:115-117,148 |
| 8245D178 | whip ATK (row 0xC4-0x33) | uranus:80 |
| 824526D0 | INT | uranus:86 |
| 824519C8 | melee attack value | uranus:98 |
| 836D3670 | STR (module fn) | uranus:64 |
| 82454000 | HP-change popup (negative = green number) | uranus:167 |
| 82239218 | play named cue "VX_NAT_Sxxx" at x,y | audio:258 |
| 82459868 | add item to actor's item lists (Martial arts) | tackle:148 |
| 823D2648 | draw one OPD frame (r3 sprite, r4 frame, r5/r6 x/y, r7 flags, r8/r9 tint) | damage:266.. |
| 823D2520 | sprite resource lookup by name hash | damage:224 |
| 825BFF28 mentioned only in comment (FNV-1 name hash). 0x823D69E0 / 823D2648 transform: comments only |
Guest globals read: 8291D9F0 entity manager (table +0xAC/+0xB0, 16-byte entries, handle check), 8291D918 collision manager (hurt lists),
8291D968 char-select manager, 828F57A4 heap, 836C1DD0 original motion table (8 bytes/motion), 836C1DCC MP-regen const, 836F1330/34 alloc stash.

## 2. Data read / written (G offsets)
Entity (owner) fields: +4 id, +8 type flags (2 player, 4 enemy, 16 hazard/projectile), +0x10, +0x2C body sprite ptr / hazard x, +0x30,
+23 "dead/ignore" byte (set to 1 to delete hazard: HolyBarrier combinations.h:328), +0x60.. , +64/+68 draw x/y, +72 unit, +0x8D4/0x8D8 pos x/y,
+0x8DC/0x8E0, +0x8EC/0x8F0 body-box centre, +0x924 player component, +0x92C weapon-table index, +0x930 control type (1 local), +0x938 net player no.,
+0x9C8 equipment array (slot*4; 0 Whip, 1 Y=CardSwap, 8..11 B variants, 12 action card, 13 attribute card), +0x9CC item lists.
Player component (Nathan's 8192-byte block, offsets decimal): +4/+8 owner link, +0x16C/0x178 martial row/cost, +0x134, +0x234 dt, +0x238 state time,
+0x248 motion request, +0x250 facing(1=left), +60, +88 stats ptr, +0x60 standing->+12 input obj (+0 held, +4 pressed), +564 dt, +572 state id,
+584 motion id, +844.. DssState (52 B), +872/876/880 draw diag, +884 audio (68 B), +948 spin timer, +952/984 bank paths, +1016 attribute, +1020 hold_time,
+1024 hit-obj, +1028 damage, +1032..1056 card-swap, +1056 action, +1060.. DEF diag, +1088 card sprite copy, +1280 summon pos, +1288 pulses done,
+1308 summon generation, +1312 tick, +1344 summon sprite copy, +1536 progress (cards owned, time, walk accum), +1572 mastery count, +1580 pair level,
+1728..2752 projectile pool (16 x 64 B), +2752 pool control (+8 bat cooldown, +12 swing age, +20 stage, +24 neptune flash, +32 gen, +48/+52 cast special),
+2816 fx lookup sprite, +3008 fx resource copy, +3136 kAllState (per-pair misc: +48/52/56 timers, +60/64/68 regen, +72 self-drain, +76 last held, +80 charge,
+84.. shadow/skeleton, +100 bone armed, +112/116 shadow ring, +132 charging, +140 press count, +176 pluto-5 flag, +184 rng, +188), +3328 shadow history (48x16),
+4096 subweapon row copies (50x70), +7680 tackle, +7744 net (104 B), +7856 summon contacts (8x40), +8176 hurt-record pointer.
Stats (player+88): +4 HP, +8 MP, +16 maxHP, +28 bonus maxHP, +0x2C MP regen/s, +308 dead flag, +388 boots%, +392 penalty%.
Hit/collider object: +0x2C/0x30 x/y, +0x44/0x48 vel, +0xA4 owner handle, +0xAC request id, +0xB0 flags (0x40000000 own-team,0x80000000 pvp; 2|0x40|element),
+0x110 damage, +0x114 duration, +0x180 attribute, +0x184 wave/particle id, +0x188 age, +0x18C phase, +0x190 TAG, +0x194 pool slot, +0x198 generation,
+0x1A0..1AC rectangle l,t,r,b, +0x2A0 seen-target list (32), +0x9F palette byte, +0x17 kill byte, +364 (whip hit) damage, +176 (whip hit) element.
Equipment/save: save+0x3E8+item byte = owned (hi nibble count, lo bits acquired); save+0x28+11*15*4 = Nathan loadout copy; save+0 = whip button; save+0x2474+48 playtime;
mastery table save+0x98E*4+(11*50+n)*4. Item ids: kWhip 0xC4, CardSwap 0xC5, Mercury 0x6CD, Salamander 0x6CE..0x6D7, Venus 0x6D9..0x6E1 etc., Tackle 0x8AD+kTackleArt.
Input: bit masks held: attack 0x20, Y 0x40, RB(personal skill) 0x100, dirs L1 R2 U4 D8, B 0x10.
Timers: all float seconds with dt from player+564 (clamped (0,0.1] else 1/60); ROM tick rate kCotmHz=59.7275 used to convert CotM tick tables.
Element bits (collision +0xB0): fire 0x100, ice 0x200, stone 0x400, curse 0x800 (holy), dark 0x8000, poison 0x2000, lightning 0x1000? (kMercuryElements h:235), physical 0x20/0x40/0x80.

## 3. Actions grouped into primitives

### P1 Projectile pool (16 slots x 64 B, projectiles_guest.h; enum :8)
Kinds: Shot(1) straight; Arc(2) gravity bomb -> Blast; Blast(3) 20-tick AoE; Orbit(4) Jupiter shields; Familiar(5) bat; Puff(6) impact;
Crash(7) controller of Item Crash waves; CrashOrbit(8) bible; Rock(9) bouncing; Homing(10); Sticky(11) stuck to target; Field(12) stationary
periodic hit; Ground(13) terrain-hugging; AllFamiliar(14) Saturn familiars 1..9; AllOrbit(15) Jupiter orbiters; Spawner(16) bursts.
Fields (h:55): kind,x,y,vx,vy,age,life,next_hit,period(hit interval),power,angle(general scratch),element,half_size(w<<16|h),first(art id),
timing(general scratch/tag e.g. 0xB0=gravity, attribute),flags(DieOnHit 1, WasHit 2, FaceLeft 4, 8 bat-fire, 16 big sprite, 32 sticks, gen<<16).
Motion rules in code:
- linear v*dt (UpdateProjectiles :343); gravity vy+=400*dt when timing==0xB0 (combos:181); arc gravity (:339)
- terrain: SweepTerrain stepping every 4 px with 5 point probes (hw,hh) -> Puff / Blast / bounce (rock :375) / ground follow (combos:164)
- homing: pick nearest enemy within 400 px, steer vx+= (dir*140 - vx)*min(1,6dt) (combos:158-163)
- orbit: angle += w*dt, position = owner + r(cos,sin); with radius oscillation 24+tick/16 and exponential follow (:349)
- familiar follow: table of 16 offsets cycled every 64 ticks + exponential blend 1-pow(.94,dt*hz) (combos:203)
- spawner: Apollo+Serpent: arcing orb bursts into 8 ice shards at 0.75 s/terrain/enemy hit (combos:170-175); Apollo+Manticore: periodic ring of 4 (:176)
- sticky (flag 32): on hit, becomes Sticky at target position, hits every period, dies if target vanishes (:403, combos:160)
- spawns of children: leaf trail (combos:182), wave controller for Item Crash (projectiles:205-227)
Lifetime: age>=life -> remove (Arc converts to Blast). Damage by period timer: every `period` s spawns a native collider (P2).
Count: 16 projectile kinds; ~40 distinct spawn recipes (per pair / per crash family) all of the form Shot(x,y,vx,vy,art,phase,power,element,life)+tweaks.

### P2 Damage/colliders (uranus_guest.h:102 NativeHit)
Allocate collider (825FC4B0), construct (82481D60), copy a vtable (0x90 B from 821EA0F0) and patch 4 slots, set pos/damage/duration/flags/rect/tag/slot,
let engine resolve against hurt volumes (damage.cpp:536-604). Tags: kProjTag (pool), kTackleTag, kSummonParticleTag, kSummonContactTag.
Variants: rectangle hit for N frames (period); one hit following Nathan (tackle, re-submitted each frame :549); moving collider = particle id
(summon, collider repositioned each frame in PrepareSummonParticle :45); negative damage = ally heal (uranus:203).
Power formulas (data-able): MagicPower = P + (P/64+.25)*INT with P = whipATK*scale*PairDamage (uranus:89); MeleePower = meleeATK*scale*PairDamage (:95).
Hit detection feedback: second 823C4E00 probe (:592-601) decides "projectile struck an enemy" -> WasHit -> DieOnHit/Puff.
Pass-through: DieOnHit flag cleared from balance json tables (kDianaPassThrough, kApolloPassThrough, kSaturnPassThrough).

### P3 Heal / HP / MP
SummonHeal (uranus:154): HP+=requested*PairHealing, clamp max, call popup 82454000. Callers: Uranus+Unicorn 16% maxHP at pulse 0 + ally collider (:193-204),
Uranus contact heal 1% on hitting (damage:642), Jupiter+Mandragora 1%/s standing still (combos:137), Mercury+Unicorn 1% per paid swing (dss.cpp:269).
Self-damage: Jupiter+BlackDog -1% maxHP per second (combos:139, owner side only). MP spend: SpendMp (:112) with replay skip; timed drain
(DssState::Drain: rate/65536*59.7275*scale per second); MP regen change at init (dss.cpp:154). Heart->x2 MP (damage:141). Subweapon cost halved (:757).

### P4 Buffs / stat multipliers / defence / immunity
Getter hooks (STR/INT/LCK, status summary, AttackValue): Venus STR% table; INT/LCK x1.25 for two attrs; attack bonus attr7 from owned-card count (Venus) or playtime (Pluto)
(progress:246); PairBonus scales only bonus part by pair level. Defence mult (physical DEF getter): Venus table {1.25,2.0,.5}, Venus+3 card count, Pluto+4 playtime.
Incoming damage (damage:660): Pluto+8 immune; Jupiter+3 post-hit invuln 4 s; Neptune 50% resist by element/physical type and flash; Jupiter+4 clears poison bit
(stone immunity wording) ; Jupiter+7 x0.5; Pluto+9 damage=1e6 (any hit kills); moving shield (Jupiter+6): cancels hits while moving; Neptune table by attribute (9 pairs same code).
Boots: speed fields temporarily raised (Pluto+Griffin +100, Jupiter+Cockatrice -50, h:299-318).
Subweapon: Pluto+Serpent second subweapon, Pluto+Manticore MP cost (see 1b).

### P5 Summons (Uranus x10, uranus_guest.h)
A 448-tick (7.5 s) timeline: enter pose 0.5 s, float, exit pose. Anchors Nathan in place (AnchorSummon writes owner pos fields, :24) and
draws a levitating body + backdrop beam (attr 8) + effect frames + core sprites with affine scale. Damage = table of "particles" (kSummonTicks/kSummonParticles:
id,left/top/right/bottom per tick) each spawning a moving collider (SummonParticleHit, power mult table :141 {1,1,1.12,1.12,1.1,.71,.84,1.32,0,.22}).
Per-attribute special: attr 8 (Unicorn) heal at pulse 0 + ally collider; attr 9 (Black Dog) per-enemy contact auras (8 slots x 40 B) that re-spawn damage
on enemy position and draw aura sprites. 3 sound cues per attr (table {350..354}).

### P6 Drawing (sprites/palettes/layers) - the exe draw override 823D2648
Rewrites frame arg r4: summon body frame, Mars attack body frame, Skeleton frame, Pluto skeleton sequence (animation tables kAll* / FxSequence(resource,phase)).
Extra layers drawn by copying the body sprite object (192 B) and calling 823D2648 again with another frame: backdrop (alpha .65), body "effect" frame (kBodyEffects[frame]),
summon effect, summon core (scale 256/core.sx), Mars effect frame, Neptune flash, Black Dog auras, each pooled projectile (PlaceAt world->screen incl. zoom),
Pluto+3 shadow echo (palette 1, history 9 entries back), Card Swap cards (render list 6, depth 60000, scaled .5).
Palette: body palette byte +0x55 offset by pulse level (gold 128-tick triangle wave, white fade 32 ticks) only for tintable frames (kBodyTintable[]);
costume palette 7->kCostumePalette; FX palette from an independent invisible weapon resource ("p_wpf0") via resource copy with +0x24 palette pointer swapped (damage:216-231).
Animation: Animations() rewrites 268 motion slots each frame: whip motions 187..192 -> per-attribute slot tables, cast slot, Mars slots, tackle motion 193 -> slot 26.
Clip index per attribute for the whip hitbox (2+attr*3+pose).

### P7 Sounds
Sound(id) = "VX_NAT_S%03u" cue via 82239218 at owner box centre. Triggers: DSS on (300/349), summon (350..354), casts, hits, swing grunts every 3rd swing (418..420),
damage (421/422 alternating), death 106, jump 101/102/103, spin loop 108 every 8 ticks, motion slot 7->120, 24->105, tackle 105. State-edge detection in FrameSounds (audio:268).

### P8 Menus / UI text
Footer "LV n  MP n" (823E4AB0), item description text id remap (823C90C0), Martial Arts input row text (823ED2E0, button glyph table from save byte 0),
Character Select palette scope, Card Swap overlay while Y held (cards drawn above Nathan), pair MP table kPairMenuMp[100].
Text resources themselves live in package TXRC (no code).

### P9 Terrain probes
SolidTerrain (823C2340 point query), SweepTerrain (5-point box stepped 4 px). Used by Arc, Shot(DieOnHit), Rock bounce, Ground crawler, Apollo orb burst, Fireball Diana.
Also terrain-safe tackle: native velocity fields + interrupts 836DC760/8C8B0.

### P10 Targeting
FindDssTarget (combos:15): nearest enemy hurt-box centre within 400 px from hurt-record table (core hurt_record, validated by flags +8&4 and +23==0),
fallback list walk of collision manager; optional "wanted" handle (sticky). Used by Homing, Sticky, Saturn familiars. HolyBarrier: entity-table loop deleting hazards (flag 16) within 32 px (combos:321).

### P11 MP costs
Per pair per use or per second; tables kMercuryMp, kMarsMp, kDianaMp, kApolloMp, kSaturnMp, kUranusCost (balance.h generated from json `cotm_costs` with scale .25, round up min 1),
kVenusDrain/kJupiterDrain/kPlutoDrain (16.16 per frame), Neptune 3276 per frame, kCrashCost[7]. Rules: Frame() RB edge toggles, gate on mp>=Cost, disable at 0 for timed actions.

### P12 Player animation / state changes
Switch cast pose via flags player+7/+8 (motion setter) on cast enter/exit (dss.cpp:221); write motion request +0x248 (tackle); velocity fields +0x150/+0x158 of the
movement object; clear +0x134; AnchorSummon pins position; consume input bits (masking RB/Y/attack) before original update (:226-228, adjust :215); Mars wind-up charge
holds attack to release on let-go (combos:221-230); Skeleton single press.

### P13 Equipment / save manipulation
Card Swap: Y held shows cards, dpad cycles owned cards of right class (CycleCard :25 via 823C98B0/823C96C8), EquipCard writes equipment slot and save copy; grants starting items
(GrantOwned: sets bytes +0x3E8+item, calls 82459868). Forces Y slot = CardSwap and obsolete B slots to defaults. Pair level = avg of two card copies capped 9.
Walking mastery: Venus+Cockatrice counts walking time, +1 mastery to equipped subweapons every 60 s (progress:261-306).

### P14 Online/replay (net)
Local Nathan announces events as 16-bit ids via 8244CA98; copies queue (16 ring) and replay with ReplayScope (no MP, no heal, no save). Event types On/Off/Cast/Swing/Attack/Subweapon.
Engine-level concern, not per-mod data; a data-driven engine needs its own equivalent replicated "event" channel.

## 4. How table-like is DSS?
100 pairs = 10 action cards (Mercury, Venus, Uranus, Jupiter, Pluto, Diana, Apollo, Saturn, Mars, Neptune) x 10 attributes
(Salamander, Serpent, Mandragora, Golem, Cockatrice, Manticore, Griffin, Thunderbird, Unicorn, Black Dog).
Already tabular (config JSON -> generated arrays): MP/drain costs, STR%, element bits, defense mult, pass-through, pair-level growth, Mercury animation slots,
Mars slot tables, summon timelines/particles/cores/sounds, art sequences, bounds, menu MP. config/dss_remaining_pairs.json classifies 59 pairs as
"actor"(31) / "passive"(17) / "melee"(9) / "complex"(2); the other 41 are Mercury(10), Venus(10), Uranus(10) + the 11 special-cased Jupiter/Pluto pairs listed below.
My classification by action (G = generic handler driven by params; C = needs own code):
| Action | Pairs | Generic/table | Custom logic | Notes |
|---|---|---|---|---|
| Mercury (whip) | 10 | 10 | 0 | element/STR/MP/anim slot tables; Unicorn heal 1%/swing is a one-liner |
| Venus (timed buff) | 10 | 4 (0,1,8?,9: STR% only) | 6 | attr2 LCK x1.25, 3 card-count def, 4 walking mastery, 5 heart x2, 6 INT x1.25, 7 card-count attack = stat modifiers w/ source expression |
| Uranus (summon) | 10 | 8 | 2 | attr8 heal+ally, attr9 contact auras; all particle data table |
| Jupiter | 10 | 5 (orbit actors 0,1,5,9 + 8 barrier mostly) | 5 | passives 2 (heal still),3 (invuln 4 s),4 (poison immune+slow),6 (moving shield),7 (x0.5) are one-line modifiers; 9 self-drain; 8 barrier loop |
| Pluto | 10 | 0 | 10 | 0 Item Crash (7 families), 1 double subweapon, 2 mastery +20%, 3 shadow echo+delayed hit, 4 def by playtime, 5 half cost, 6 boots +100, 7 atk by playtime, 8 invuln, 9 skeleton. Only 4,6,7,8 are pure stat-mods |
| Diana (swing shot) | 10 | 8 | 2 | attr 0..9 parameter rows for vx/vy/count/life/art/phase/pass-through; 5 (stone) alternate whip slots, 7 (Thunderbird) spinning field (combos:142) |
| Apollo (direct cast) | 10 | 3 (0,2,4/8 variants) | 7 | counts[] + per-attr switch: spawners (1,6), fields (3,5), homing (7,9), ground (3): mostly "kind + params" |
| Saturn (familiar) | 10 | 5 (auto-attack 1,3,5,7 + 0 bat) | 5 | 6,8,9 spin-triggered shots; 5 melee ranged check; 9 hold-charge shot with art by charge level |
| Mars (melee weapon) | 10 | 7 | 3 | threshold/hit-count/reach/power tables; 6 wind charge, 7 multi-hit with press count, 9 ring of 8 shots |
| Neptune (resist) | 10 | 10 | 0 | 50% resist by element bit or physical bit table + flash |
Totals (approx.): fully table/generic 52-55; parameterised kind with 1-2 small special branches ~25-28; bespoke 17-20 (all Pluto except 3-4, plus Venus-extras and a few Apollo/Saturn).
Hard-coded per-pair magic numbers in code (not yet in JSON): ~60 literals (counts[]{1,1,1,5,6,1,1,1,8,1}, per-attr spawn vx/vy/life/power mults, power[10] summon, reach/threshold in OtherMelee, etc.)
that could move to the table with no logic change.

## 5. Control-flow patterns
- State machines: DssState{enabled,cast_remaining,fade,pulse,paid_swing,previous_rb}; edge detection on RB (rb && !previous_rb); cast timer + enable; native state ids
  (1..9 ground, 11..16 air, 23..25 attack, 37 command) and motion ids (187..192 whip) are read to gate effects (WhipState :133). Tackle: 3 phases windup/dash/brake by state time.
- Timers: per-entity float seconds decremented by dt; tick-table timelines (ROM ticks / 59.7275); cooldowns in kAllState offsets 48/52/56; 2 s net resend.
- Randomness: xorshift32 seeded per player (RecordDssSwing :241) for 1-in-16 big bone; deterministic hashes (i*79+wave*29)%200 for holy rain x positions; owner rolls and announces to copies.
- Math: sin/cos ring placement (angle=i*2pi/n), exponential smoothing 1-pow(k,dt*hz), linear pair growth, clamps, floor.
- Per-entity state: everything lives in Nathan's 8192-byte extension (offset constants), allocated once; generation counters to invalidate stale pooled colliders.
- Entity-table loops: HolyBarrier iterates the entity manager (16 B entries); FindDssTarget iterates hurt-box records; 8246D8E8 iterates entities to find the Nathan currently updating.
- Scoped state: C++ RAII scopes (ReplayScope, DssSpeedScope, ScopedDrawTarget, WeaponScope, ScopedHeart) temporarily change globals/fields around a call to the ORIGINAL function.
  In data terms: "temporarily modify X for the duration of calling native function Y" is a recurring primitive (boots field, input masks, DEF diag, palette byte).
- Call-the-original wrappers: most overrides are `pre; __imp__sub_X; post` (modify args/return). That pattern is also expressible declaratively (pre-patch args, post-scale return).
- Everything is gated by "is this Nathan" (vtable ptr == kVtable) and "local vs copy".

## 6. What could become data
### D1 Pure tables (JSON, interpreted by a fixed engine kind)
- Per-pair rows: MP/use, MP/s, STR%, element bit, defence mult, level-growth, pass-through, anim slots, sound ids, menu footer MP.
- Projectile "recipes": kind + (x,y offset, vx,vy, life, period, power scale, element, art id/phase, half size, flags, gravity, count, ring/fan layout, children).
- Orbit/familiar/field actors: kind, radius, angular speed, art, period, power.
- Summon timelines: tick table of particle rectangles, power mults, sounds, effect frames.
- Resist/immunity table: pair -> {element mask or physical mask, factor, flash}.
- Stat modifiers: {stat (STR/INT/LCK/DEF/ATK/speed boots/penalty), mult or add, only-bonus-part flag, optional source expression}.
- Item Crash families: wave recipes (count, spawn layout, art, timing).

### D2 Needs an expression language (small, pure)
- Power formulas (P+(P/64+.25)*INT; pair growth), clamps/floor/min/max, trig for rings.
- Conditions on native fields: state id ranges, motion ids, held buttons, MP/HP thresholds, "standing still" (pos delta < .01), hit counters, hold time.
- Per-frame stat sources: owned-card count*0.02 capped 20; playtime/360 capped 20 *0.01; time since X; counters with carry.
- Targeting query: nearest hurtbox within R, optionally same handle; "all hazards within r" selection.

### D3 Needs script/state-machine form (declarative, event driven)
- "On event (button edge, swing start, hit, damage taken, timer) do actions": spawn projectile, spend MP, heal, set timer, play sound, set flag.
- Item Crash waves, Apollo+Serpent orb->8 shards, Saturn familiar attack cycle, Mars wind charge (hold/release), Pluto shadow (record history, replay delayed hit),
  Skeleton (single-press attack, 1/16 big bone), Jupiter regen-after-still, 4 s invuln after hit.
- Draw script: layered extra sprites with frame, offset, alpha, palette, list/depth, conditioned on state.
- Menu/text hooks: footer values, description remap (table-driven: pair -> text id).

### D4 Needs real code (or engine-provided native nodes)
- Rebase and patch Simon's module (the move set): jump/fall/slide/crouch/whip motions, hitbox clips, input state machine live in Simon's own compiled module
  (836D*** functions, 836C1DD0 motion table). Nathan overrides 16 of them and calls the rest; his moves are NOT written in his C++.
- Engine/draw internals: the sprite-instance copy, resource/palette pointer swap, world->screen PlaceAt, list/depth fields (+0x78,+0x60), render-list ordering.
- Collider object construction with vtable patching (could be one engine primitive "SpawnHit(rect,damage,duration,tag)").
- Collision-result feedback (probe 823C4E00) and contact callback to know a projectile struck.
- Card Swap UI, Martial Art registration/menu row (needs game-function calls with specific calling conventions).
- Animation: rewriting the whole 268-entry motion table at runtime (data: table map action->slot per condition).
- Online replication events: a generic "announce event id" channel in the engine; not per-mod.
- Tackle: is a state entry (37) replacement; needs engine-supported "custom state with enter/update/exit callbacks + velocity writes".

## 7. Summary table
| Primitive | Count (distinct uses) | Data-friendly? |
|---|---|---|
| Per-pair parameter rows (MP, STR%, element, def, slots, sounds, art) | ~15 tables x 10 (x10) | table |
| Projectile kinds (shot, arc, blast, orbit, familiar, puff, crash, crash orbit, rock, homing, sticky, field, ground, all-familiar, all-orbit, spawner) | 16 kinds, ~40 recipes | table (kind + params), spawner/crash waves = script |
| Native hit/collider spawn (rectangle, following, moving particle, heal) | 4 variants / 25+ call sites | engine primitive + table |
| Damage formulas (magic, melee, pair growth) | 3 | expressions |
| Heal / self-damage / MP drain / MP gain | 6 sites | expressions + engine primitive |
| Stat multipliers (STR, INT, LCK, DEF, attack bonus, boots, MP cost) | ~12 pairs | table/expressions |
| Damage reduction, immunity, invulnerability, resist+flash | ~14 pairs | table/expressions (a few need hit-event script) |
| Summons (Uranus timeline, particles, contacts) | 10 pairs | table (+2 script) |
| Sprite frame / sequence / alpha / palette / layer draw | ~12 extra layers, 1 body rewrite | script (draw script) + table; engine internals needed |
| Animation slot remapping (268 motions) | 1 | table |
| Sounds (named cue at position, edge-triggered) | ~25 triggers | table |
| Menu/UI text and footers | 4 hooks | table + engine hook |
| Terrain probes (point, sweep) | 2 | engine primitive |
| Targeting (nearest enemy, handle lock, hazards in radius) | 3 | engine primitive + expression |
| Input handling (edge, hold-charge, mask, combo) | ~8 | script |
| Player state/motion queries (state id, motion id, facing, pos) | ~20 reads | expression operands |
| Player state changes (motion request, velocity, anchor, pose flags) | ~6 | script/engine primitive (tackle = custom state) |
| Equipment/save manipulation (cycle cards, grant items) | 4 | no (needs native calls); maybe script with engine primitives |
| Timers/cooldowns/state machines | ~25 | script |
| Randomness (xorshift, hash positions) | 3 | expressions (seeded RNG primitive) |
| Per-entity scratch state | ~60 fields | script variables |
| Online replay/announce | 1 system | no (engine) |
| Hooks of native functions (pre/post arg or return patch) | 33 (16 module + 17 exe) + 8 chain | table (patch rules) for ~10 getters; rest script |
| Move set from Simon's module | ~40 module functions | no (stays native) |
