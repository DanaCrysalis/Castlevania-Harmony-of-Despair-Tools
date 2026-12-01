# Inventory of primitives: Dana's Glyphs (Refectio, Arma Custos) and Shield Rod

Sources (root = work/cvhdmods_dl/x/CVHDmods-main):
- G-R = mods/glyphs/src/refectio.cpp (591 lines)
- G-A = mods/glyphs/src/arma_custos.cpp (424)
- SR  = mods/shield-rod/src/shield_rod.cpp (1363)
- core/runtime/hod_hooks.h, hod_hub.cpp, hod_overrides.cpp, hod_guest.h; core/hooks.json (generated table)
- NOT in the checkout: the generated headers (refectio_balance.h, arma_custos_balance.h, shield_rod_balance.h, shield_rod_sotn_trace.h, shield_rod_audio.h). Numbers below come from mods/*/config/*.json where given. SR's big tables (kSotnClips / kSotnTicks / kSotnEvents / kSotnChildren / kSotnQuads / kSotnArt / kSotnSounds / kShields) are already DATA (traced from the SotN disc by a Python tool), so the spell timelines are not code.

"owner" = player controller object (guest ptr). "handle" = generation handle; resolved with EntityOf (hod_guest.h:12-23: [0x8291D9F0] manager, +0xAC table, 16-byte entries, check entry+0 == handle).

---------------------------------------------------------------------------
## 0. The hub (core/) in one page

- 13 shared hooks (hod_hooks.h:56-72, hod_hub.cpp:46-60), each a CHAIN of handlers sorted by `order` (lower = outer). Handler signature `void(PPCContext& ctx, uint8_t* base, const Next& next)`. A handler may: run before next, after next, around it, or not call next (consume) and set ctx.r3 itself.
- Mod on/off switches (hod_mods.cpp, README): per-feature, decided once at first hooked call from hod_native_mods.txt / dlc_packages.txt.
- Shape observers (HOD_SHAPE_OBSERVER): called after every collision-shape registration (823C4C40) under the collision lock, with original regs + owner handle + result.
- Core's own overrides (hod_overrides.cpp:84-105): collision-list lock (823C5098), crash guard for invalid collision requests (823C4EC8, rejects pointers not in [0x10000,0xE0000000) or unaligned, returns 0). These are engine safety, not mod logic.
- The 13 hooks (address, what, args):

| Hook | Addr | Role | Used by (these 3 mods) |
|---|---|---|---|
| kSpawnEvent | 8244CA98 | player spawn event / online carrier "kind 11" | SR (replay) |
| kColliderPrepare | 824823A0 | attack-collider prepare phase | SR |
| kColliderAttack | 824827F0 | attack-collider attack phase | SR |
| kShapeRegister | 823C4C40 | collision shape registration | SR (GuardShape + observer TargetShape) |
| kEnemyHp | 82246DF0 | enemy HP transaction (r3 enemy, r4 flags, r5 pair) | SR |
| kPlayerUpdate | 8244FFF8 | player update, f1 = frame seconds | G-R, G-A |
| kSkillFactory | 82487EF8 | skill factory (r3 kind, r4 index, r5 owner handle, r6 pos/launcher+0x48, r9 level-1) | G-R, G-A |
| kSkillPreload | 8248A690 | skill preload on equip (r3 kind, r4 index) | G-R, G-A |
| kOwnerDraw | 824476B8 | owner (body) draw, after-images included | G-R, G-A, SR |
| kPhysicalDefense | 82451AA8 | physical DEF -> f1 | SR |
| kStatusSummary | 8245D9A0 | status/equip screen summary (r3 character, r4 out) | G-A, SR |
| kIncomingDamage | 8244BF10 | incoming damage or heal (f1 amount, r7 element) | SR |
| kAttackValue | 82452658 | STR/attack value getter -> f1 | G-A |

Own (non-hub) overrides in SR: 82450658 guard start (SR:1220), 824519C8 weapon attack (SR:1230), 824526D0 INT total (SR:1244), 825CEFA0 / 825CED10 sound-bank creation, log only (SR:1206, 1212).

---------------------------------------------------------------------------
## 1. REFECTIO (G-R) - Shanoa glyph, heal over time

Design: the glyph row, text, MP, drops are DATA (a DLC glyph row built by a Python tool). The C++ only supplies what the game's glyph class table lacks: the skill object.

### 1.1 Hooks (G-R:588-591, handlers 546-586)

| Hook (order) | Before/after next | What the handler does |
|---|---|---|
| kSkillPreload 8248A690 (10) | consumes if (kind==3 && index==kGlyphIndex 8), else next | RequestLoad of the effect sprite; sets r3=1 ("handled") |
| kSkillFactory 82487EF8 (10) | consumes for (3, 8), else next | Cast(); sets r3=0 (natively "no object"). Detects hand-item launcher by `lr == 0x8246FC40` -> launcher = r6-0x48 |
| kPlayerUpdate 8244FFF8 (30) | next first, then work | Frame(): heal ticks + FX timers, with f1 (frame seconds) saved BEFORE next |
| kOwnerDraw 824476B8 (20) | next first, then work | Draw(): rings, smoke plume, flecks after the body |

### 1.2 Game functions CALLED (via rex::runtime::ResolveIndirectFunction(addr), with a COPY of ctx so caller regs are untouched)

| Addr | Purpose | Args | Where |
|---|---|---|---|
| 82533878 | spell power formula (kind, index, owner handle, level) -> f1 (negative = heal): L1+(Lmax-L1)*lvl/8 + (P/64+.25)*INT | r3=3, r4=glyph idx, r5=handle, r6=level&0xFF | G-R:454-459 |
| 82454000 | green recovery number popup | r3=owner, r4=0, r5=-ceil(gained) | G-R:431-435 |
| 8245D008 | add mastery point (game rate + Master Ring applied inside) | r3=handle, r4=3, r5=glyph idx | G-R:497-501 |
| 823D2520 | sprite resource lookup by FNV-1 name hash (fills +12 of a sprite instance) | r3=scratch sprite copy | G-R:187 |
| 82486F58 | skill resource preload (path, 0) | r3=guest path "DLCnn:data/..." | G-R:226 |
| 823D2648 | draw sprite frame (the one draw primitive) | r3 sprite instance, r4 frame, r5/r6 x/y int, r7 flip(2=mirror), r8 vertex RGBA (low byte = alpha), r9=0 | G-R:262 (via __imp__) |
Host-side calls (not guest): REX_KERNEL_FS()->ResolvePath to find which DLCnn: device holds the package (G-R:211-217); REX_KERNEL_MEMORY()->SystemHeapAlloc for scratch (G-R:162).

### 1.3 Data read / written

| Field | Meaning | Where |
|---|---|---|
| [0x8291D9F0]+0xAC/+0xB0 | entity handle table | G-R:71-81 |
| owner+8, bit 2 | "is a player" flag | G-R:83 |
| owner+0x924 | player object | G-R:83 |
| owner+0x930 == 1 | local control (this machine's player; remote copies are 'online') | G-R:85 |
| player+88 | stats object | G-R:88 |
| stats+4 | HP (float), stats+16 / +28 max HP base / bonus, stats+308 (!=0 -> counts as not alive here) | G-R:92, 427 |
| owner+0x2C | body sprite instance (copied for FX) | G-R:450 |
| body+0x28/+0x2C | sprite scale x/y, body+0x1C&1 flip | G-R:314, 366 |
| owner+0x8EC/+0x8F0 | world X/Y (float) | G-R:312, 519 |
| launcher+0x9C | "already fired" byte on the hand-item launcher | G-R:443 |
| [0x8291D9C4], [0x8291D920] | resource registry / resource manager (per stage) | G-R:203 |
WRITES: stats+4 (HP, direct store, clamped to max) G-R:430; launcher+0x9C G-R:444; scratch sprite fields (+12 resource, +0x54/55, +0xA0, +0xA4, +0x1C, +0x28/+0x2C scale, +80 opacity, +140 additive, +48/52/56 pivot/rot, +116/118 offsets) G-R:237-251; sprite vertex floats/colors of the queued packet (+424 -> vertices, 40 bytes each: x +0, y +4, color +28) G-R:395-417.
Timers: seconds from f1 of player update, clamped (<=0.25) G-R:475, 484; "frames" = seconds*60 for FX G-R:475.
Equipment/input: none.

### 1.4 Actions -> primitives
- HEAL: direct HP store (clamped) + 82454000 popup. Not through a game heal function (differs from SR Recover which also calls 8244E3C8).
- TIMED TICKS: 20 ticks x 1.0 s (config), whole-HP amounts floor(T*k/n)-floor(T*(k-1)/n) G-R:491.
- MASTERY: 8245D008 per ticking heal.
- DRAW SPRITE FRAME: scratch copy of the owner's body sprite instance with resource swapped, then 823D2648 (G-R:233-264). Layers: drawn after the owner draw (so layer = whatever the owner draw submits last; no explicit layer/palette API used). Blend: additive flag at +140. Opacity via vertex alpha in r8.
- Custom VERTEX WARPING of the plume (DrawSmoke, G-R:357-422): edit the queued packet's 4 vertices (x, y, color) per band after 823D2648. Clearly general computation.
- LOAD RESOURCE: 82486F58 once per stage, with host-side device discovery (G-R:202-228).
- SOUND: none. DAMAGE: none. NETWORK: implicit only (see 1.5).

### 1.5 Control flow
- Per-owner state structs in fixed host arrays of 8 (Regen G-R:95-103, Fx 128-142) with linear Find/alloc by owner pointer; guarded by one mutex.
- Liveness checks every frame: handle resolves to same owner, player flag, local, alive; else clear state (G-R:478).
- Online: only the caster's machine heals (Local); HoD syncs HP. The effect shows on every machine that sees the cast (Fx not gated on Local) G-R:447-452.
- Restart semantics: recast restarts, no stacking; 0.5 s repeat guard for non-launcher callers G-R:466. Launcher once-only flag G-R:442-445.
- Math: lerp, fmod, sin, floor, xorshift RNG per Fx (G-R:151), FNV-1 hash (G-R:155).
- Loops: over fixed arrays (flecks 16, trail 2*bands+2), a while loop to catch up fractional ticks (G-R:487), 60 Hz resampling loop (G-R:323).
- FX state machine: ring timer (frames, two staggered 2-frame-step rings), smoke countdown, fleck emitter with spawn countdown. Values in config "fx" block (wisp_* etc).

---------------------------------------------------------------------------
## 2. ARMA CUSTOS (G-A) - Shanoa STR buff glyph

### 2.1 Hooks (G-A:419-424, handlers 378-417)

| Hook (order) | Order wrt next | What |
|---|---|---|
| kSkillPreload (20) | consume for (3, 9) | Preload() -> RequestLoad, r3=1 |
| kSkillFactory (20) | consume for (3, 9) | Cast(), r3=0 |
| kPlayerUpdate (20) | next, then work | Frame(): buff timers, mastery clock, KeepLoaded |
| kOwnerDraw (30) | next, then work | Draw(): ring burst + Cerberus head |
| kStatusSummary (20) | next, then work | Summary(): show buff in menus |
| kAttackValue 82452658 (10) | next, then ctx.f1 += StrengthBonus | live STR getter |

### 2.2 Game functions CALLED
Same set as Refectio minus 82533878 / 82454000: 8245D008 (mastery, G-A:335), 823D2520 (G-A:143), 82486F58 (G-A:179), 823D2648 (G-A:216). Plus 8245CCE8 (returns local player's handle; r3=0) for the menu summary, G-A:293-294.

### 2.3 Data read / written
- Same owner/player/stats/handle/local/position/body fields as 1.3.
- player+0x250 == 1 : facing left (G-A:84-89).
- owner+0x9C8 : equipment array, 15 slots of 4 bytes, weapons in slots 0/1 (G-A:218-232). Item id for the glyph = 0x80D + glyph index (G-A:220). Dextro/Sinestro Custos item ids 188/189 (config) compared in slots 0/1 (CustosPair).
- stats+4 HP, stats+16/+28 max HP -> missing-HP fraction (G-A:276).
- Status screen output block `out` (8245D9A0): +0x1C STR (float), +0x10/+0x14 per-hand ATK (G-A:299-307). character 0 = live, 6 = Shanoa.
- Writes: out+0x1C, out+0x10/+0x14 (menu only); sprite scratch as in 1.3; launcher+0x9C; NO write to stats for the buff (it is a getter hook: f1 += bonus at G-A:415), so food buffs are untouched.
- Timers: remaining (60 s, caster's machine), visual (60 s, any machine), shown (head clock), ring (frames), mastery (seconds -> 1 point every 1.5 s), game, wall clock (log only).

### 2.4 Actions -> primitives
- STAT BUFF via GETTER HOOK: STR += bonus. Bonus = (str_level1 + (str_max - str_level1)*level/8) * (1 + 1.5*missingHP) * (1.5 if both weapon slots hold Custos pair). G-A:270-282. Config: str_level1 10, str_max 25, missing_hp_bonus 1.5, pair 1.5.
- MENU DISPLAY: re-derive weapon base from shown ATK and STR and add (W/64+.25)*bonus to each hand (G-A:306-307). Inverse formula.
- MASTERY by clock.
- DRAW: ring burst (additive, 2-step frames, two staggered rings) + head sprite (frame loop table kHeadLoop, offset +-20/-42 scaled by body scale, mirrored when facing left, opacity = 0.75*fade-in(0.3 s)*fade-out(1 s)). G-A:341-371.
- LOAD RESOURCE with retry policy (up to 4 requests per stage, once per second check, give up) G-A:157-192.
- No sound, no damage, no heal, no projectile.

### 2.5 Control flow
- Same per-owner array-of-8 pattern; recursive mutex because STR queries come from other threads while a cast holds the lock (G-A:104).
- Conditions: Equipped(any of 15 slots) gates the sprite preload; Local gates remaining/mastery; alive = HP>0 only (NOT stats+308, G-A:78-83).
- State machines: visual/shown/remaining/ring/mastery timers; end events logged.
- Math: clamp, min, lerp-free; mostly arithmetic. One while-loop for mastery catch-up (G-A:332).

---------------------------------------------------------------------------
## 3. SHIELD ROD (SR) - Alucard, 13 shield spells

Structure: weapon "Shield Rod" (data: config/shield_rod.json: weapon_index 160, sprite 27, attack 16, ...). Combo: hold shield on X/Y, press the other button while the Rod is in the other slot -> spell chosen by the shield's item id (kShields table). Spells are replays of recorded SotN parent routines: kSotnClips/Ticks/Events/Children/Quads tables (DATA) drive per-tick sprite frames, quads, sounds, hitboxes and "factory events".

### 3.1 Hooks

| Hook (order) | Position | What the handler does |
|---|---|---|
| 82450658 (own, guard start, every frame) SR:1220 | after native | Frame(): per-frame update of all spell state + combo detection |
| kSpawnEvent 8244CA98 (30) SR:1256 | before next, then next always | if kind==11, sub==1, r9&0xFFFF=='SR', r10&0xFFFF=='OD', owner is a player and NOT local -> Replay(spell for item r4) |
| kColliderPrepare 824823A0 (20) SR:1267 | consume if collider is ours | PrepareHit(): age/expiry/shield-follow/submit |
| kColliderAttack 824827F0 (10) SR:1274 | consume if ours | ResolveHit(): resolve overlaps, detect "touched enemy" |
| kShapeRegister 823C4C40 (10) SR:1283 | around next | GuardShape: detect the native guard rectangle (lr==0x8244B5B4, flags==0x80000010, shape vtable 0x821E10C0), read its 4 floats before next, record after |
| shape observer TargetShape SR:1295 | after registration | CaptureTarget: record enemy centre positions into a 512-entry ring |
| kEnemyHp 82246DF0 (10) SR:1305 | around next | detect real HP loss from a tagged collider, then Recover (lifesteal) |
| kOwnerDraw (50) SR:1324 | after next | Draw(): all spell art |
| kPhysicalDefense (20) SR:1331 | after next | f1 += DEF bonus |
| 824519C8 own SR:1230 | after next | weapon ATK: f1 += ATK buff + rod-with-shield bonus |
| 824526D0 own SR:1244 | after next | INT: f1 += buff |
| kStatusSummary (30) SR:1338 | after next | menu values |
| kIncomingDamage 8244BF10 (10) SR:1346 | before next, may consume | invulnerable -> r3=-1 (cancel); resist -> f1*=0.5 |

### 3.2 Game functions CALLED (Call/ResolveIndirectFunction; * = also hit by hub hooks)

| Addr | Purpose | Args | Where |
|---|---|---|---|
| 823C8BE8 | item id -> item row | r3 item | SR:203 |
| 8246C700 | row -> category (14 = shield) | r3 row | SR:204 |
| 82239218 | play sound by cue name at world pos | r3 guest string, r4 x, r5 y (ints), r6=1 -> r3 -1 on failure | SR:219-222 |
| 82590680 / 82590878 | queue + kick loading of SE_SHIELDROD.xsb/.xwb sound bank (kind 1/2, "common" group 0) | r3 path, r4 kind, r5 0 | SR:258, 261 |
| 823C2D80 | floor push-out distance (x,y,0,0) | ints | SR:299 |
| 823C2468 / 823C2720 | wall push-out sideways | ints | SR:301 |
| 824526D0 | INT total -> f1 | r3 owner | SR:306 |
| 825FC4B0 | heap alloc (r3 heap=[0x828F57A4], r4 size 832, r5 0) | | SR:341 |
| 82481D60 | init attack-collider (r3 obj, r4 0, r5 owner handle, r6 12) | | SR:346 |
| 82484180 | submit attack area to collision lists (r3 hit, r4 hit+0x1A0) | | SR:329, 1117 |
| 823C4E00 | collision query (out ptr, request, mask) used twice in ResolveHit | | SR:1149, 1154 |
| 82223348 | game/save model singleton getter | r3 0 | SR:1143, 1179 |
| 8244CA98 | spawn event, used to ANNOUNCE a cast online (own stack frame built at sp-0x400) | r3 owner, r4 item, r5 11, r6 1, r9 0x5352, r10 0x4F44 | SR:524-534 |
| 82454000 | green recovery popup | r3 owner, r4 0, r5 -8 | SR:977 |
| 8244E3C8 | HoD "heal" resource call (MP via hearts: f1=1, r5=0, r6=1) | | SR:980-981 |
| 8245CCE8 | local player's handle | | SR:1173 |
| 823D2520 | sprite lookup by hash | | SR:1003 |
| 823D2648 | draw sprite frame | r3 sprite, r4 frame, r5/r6 x/y, r7 0, r8 0xFFFFFFFF, r9 0 | SR:1031 |

Also written into a freshly built collider (SR:344-352): vtable-like table copied from 0x821EA0F0 (0x90 bytes) to hit+512, function pointers 0x824827F0 (attack), 0x824823A0 (prepare), 0x825F4170 at table+0x24/+0x1C/+0x80/+0x78.

### 3.3 Data read / written

Player/owner (see 1.3 for the shared ones): owner+4 handle, owner+8 flags (bit 2 player, bit 4 enemy, 0x1A busy/special), owner+0x17 (dead byte for enemies), owner+0x924 player, owner+0x930 local, owner+0x938 player number, owner+0x9C8 equipment array, owner+0x2C body sprite, owner+0x8EC/8F0 position, owner+0xA64 (remote guard slot, comment only).
Player: player vtable at +0 (0x83002DA0 = Alucard), +88 stats, +0x250 facing (1=left), +0x2C0 input block (+0 = held buttons mask; X=0x20, Y=0x40), +0x2F0 guard slot (-1 none).
Stats: +4 HP, +8 MP (written: spell cost, leech drain 1 MP/8 ticks), +16/+28 max HP.
Enemy: enemy+8 flags, enemy+4 handle, enemy+152 HP (float, compared before/after).
World/stage: [0x8291D918] stage collision manager: +16 map header (width u16 at +4, height u16 at +6, tiles 16 px), +20 region grid (u16 per tile, high byte = region). [0x8291D968]+0x14 -> array of 6 player handles. [0x82930B10] audio queue mutex ("changed" detection for sound bank).
Equipment/items: kWeaponItems range 0x33..0x226; Rod = kRodItem; shield category 14; slots 0/1; Alucard Shield = kShields[11].item.
Save model (menus): game+0x1018 + (2*15+slot)*4-20 for Alucard's saved weapon slots (SR:1182).
Collider fields: +0 table ptr (hit+512), +0x17 kill flag, +0x2C/+0x30 centre x/y, +0x44/+0x48 velocity 0, +0x9F repeat-hit key byte, +0xA4 owner handle, +0xAC request, +0xB0 flags (element bits |2|0x40; hi bits team masks), +0x110 damage (float), +0x114 repeat-hit window seconds, +0x180 0xFF, +0x184 generation, +0x188 age, +0x18C status bits (1 submitted, 2 resolved), +0x190 tag 'SRKN', +0x194 owner, +0x198 last-target, +0x1A0..+0x1AC rect (l,t,r,b ints). Element bits: 0x100 fire, 0x400 thunder, 0x1000 dark, 0x8000 (medusa).
Status screen `out`: +0x10/+0x14 ATK per hand, +0x18 DEF, +0x20 INT, +0x3C fire res, +0x44 thunder res, +0x4C dark res (percent) (SR:1171-1200).
Timers: per-frame counters (SR uses whole frames: buff = kBuffFrames, leech, invulnerable 96 ticks, notices 120, knight 360 max walk frames / 90 fall); `generation` counter to tie colliders to a spell instance.

### 3.4 Actions -> primitives (counts in section 5)
- SPAWN COLLIDER (damage area): Hit() builds a native short-lived attack collider (SR:332-383): alloc 832 B, init, copy template, set pos/size/damage/element/repeat key/tag, submit (82484180). AreaHit (SR:443-469) clips a big rectangle and emits one collider per map region touched. KnightHit, QuadHit (tile quad into strips), per-tick hitboxes from table, Iron blade 8 tiles, Skull beam, Dark screen burst, Medusa head 6x6.
- DEAL DAMAGE: not by a damage call: the collider carries `damage = MagicPower(p) = p + (p/64+.25)*INT` (floor, >=1) and the game applies it. Remote owners' hits only display, damage applies on caster machine.
- HEAL: Recover() (SR:963-984) on a tagged hit that really lowered enemy HP: HP+8 clamped (direct store) + popup 82454000 + MP+1 via 8244E3C8; invulnerable 96 ticks; once per target per contact window.
- STAT BUFFS (timed, per player, shared to allies within 320x240): ATK, DEF, INT via getter hooks; fire/thunder/dark resistance halve incoming element damage (kIncomingDamage). Amount kBuffAmount (single constant from balance header, ATK +20, DEF +20, INT +20 per comments).
- INVULNERABILITY window: kIncomingDamage consumes with r3=-1 (SR:1347).
- SPEND MP: stats+8 -= cost (SR:570); drain 1 MP per 8 ticks for the empowered shield (SR:877).
- DRAW SPRITE FRAME: DrawFrame (SR:988-1033): look up resource by name "P_ARSH%02X" (FNV-1, 823D2520), scratch copy of the owner's body sprite, set pivot compensation from table (kSotnArt: pivot - origin), scale, opacity (+80), blend (+140: 0 alpha, 1 additive), rotation (+56), flip (+0x1C), tint r8; call 823D2648. DrawQuad (SR:1036-1052) rewrites the 4 vertices (x, -y, color, uv) of the queued packet to render the original PSX quads with priority order (DrawTick SR:1053). Layer = after owner draw, not selectable.
- PLAY SOUND: SoundAt (SR:210) by cue name + world x/y; cues from kSotnSounds at exact ticks; refused-cast cue "SE_SYS_GET_MAGICITEM"; cast cue "SE_SR_0641"; skull "SE_SR_0660"; custom sound bank loaded at runtime (EnsureSounds).
- LOAD RESOURCE: sound bank (xsb/xwb) only; spell sprites are resolved by name and assumed loaded with the equipped weapon (no preload call).
- ANIMATION / MOVE OBJECT: no change to the player's animation. The Axe Knight is a host-simulated entity (walk, gravity, slopes via floor push-out, wall check, swing) SR:582-633. Medusa head: homing with turn limit (SR:803-818). Actors integrate positions from table per tick.
- NETWORK: ANNOUNCE a cast by queuing a carrier spawn event (kind 11/sub 1) with tag "SR","OD" (SR:524-534); peers replay (SR:1256-1262, Replay SR:540). Buff sharing loops over the player list and applies buffs on the local machine for local players (SR:640-663). MP/damage/buffs stay on caster's machine; visuals everywhere.
- BUTTON INPUT: held mask, edge detection `pressed = held & ~prev` (SR:898-900); combination "shield held on slot A and Rod pressed on slot B" (SR:904-912).
- LOG lines everywhere (REXLOG_INFO) - diagnostic only.

### 3.5 Control flow
- State per owner (State struct, 8 slots + 96 EffectActor + knight + visual + notices), linear Find with validity check (handle->owner->player->vtable) that clears stale slots (SR:175-195).
- Spell clock: visual.t increments each frame; per tick: SpawnChildren (table-driven start==t), Dispatch factory events (type 55 = buff variants 6/7/8/9/10/15; 88 = knight; 44 = leech; 96 = Dark area), sounds at ticks, periodic hit every 6 frames, then ++t (SR:787-799).
- Child actors: age counter, life from table, per-spell special cases (Medusa homing with atan2/remainder/turn cap, Iron blade tiling, Skull beam quads, Fire/Dark quad tiles, default tick hitbox) SR:800-868.
- Leech (Alucard Shield, empowered): condition (local ? held button of shield slot : snapshot guard slot), MP drain every 8, hit every 6 frames at guard rectangle captured from the native guard registration (GuardShape/ObserveGuard/HeldShieldBounds, with mirror fix on turn) SR:869-885.
- Targeting: ring of last-seen enemy centres from the shape observer (250 ms freshness, nearest within 600 px) SR:719-738.
- Random numbers: none (SR is deterministic; table-driven).
- Math: atan2, cos/sin, hypot, remainder, lerp-like interpolation, clamp, stable_sort by priority (DrawTick), 2D rectangle min/max, 16.16 fixed point from tables (/65536).
- Loops over entity table: loop over 6 player handles (ShareBuff), over 512 targets (ClosestEnemy), over map regions covered by an area (AreaHit), over 96 actors, over up to 128 quads per tick.
- Threading: recursive mutex `lock`, `target_lock`, hub collision lock; lock order state -> collision lock (SR:387).
- Re-entrancy hacks: scratch guest memory allocated from SystemHeapAlloc; a fresh guest stack frame for the Announce call (SR:528); PPCContext copies.

---------------------------------------------------------------------------
## 4. Recurring "mechanism" helpers (copy-pasted, identical in all three files)

1. Entity handle -> object (EntityOf) - hod_guest.h; copied in G-R:71, G-A:59, SR:90.
2. PlayerOf / Local / Stats / Alive - G-R:82-93, G-A:70-83, SR:171-199.
3. Scratch sprite + name hash + 823D2520 lookup + 823D2648 draw (G-R:155-264, G-A:117-217, SR:939-1033).
4. DLC device scan "DLC00..DLC63" -> found path -> 82486F58 (G-R:202-228, G-A:157-181).
5. Per-owner state arrays + Find/alloc (all three).
6. "next, then add" getter wrappers (INT/ATK/STR/DEF/summary).
7. Frame-seconds -> timers with clamp 0.25 s.

---------------------------------------------------------------------------
## 5. Per-primitive count and data suitability

Counts are places where the code uses it (per file: G-R / G-A / SR).

| Primitive | Uses | Declarative event->condition->action? |
|---|---|---|
| Hook skill-factory consume (kind,index -> effect) | 2 / 1... (G-R 1, G-A 1) | YES: "on cast of glyph N: run action list" |
| Hook skill-preload (kind,index -> load resource) | G-R 1, G-A 1 | YES (declare resources; the engine preloads) |
| Hook player update (per-frame tick) | G-R 1, G-A 1, SR 1 (82450658) | YES as `every frame while <state>`; handler body is expressions/state |
| Hook owner draw (after body) | 3 | YES as `draw` section; draw bodies need expressions |
| Hook getter (+= bonus to ATK/STR/INT/DEF) | SR 3 (ATK, INT, DEF), G-A 1 (STR) | YES: `stat_bonus stat=STR value=<expr> while=<buff>`; expression: level lerp, missing-HP multiplier, pair multiplier |
| Hook status summary (menus) | G-A 1, SR 1 | EXPRESSIONS: derived from the same stat_bonus; the engine can synthesise it automatically (need inverse ATK formula for STR) |
| Hook incoming damage (cancel / x0.5 by element) | SR 1 | YES: `on_incoming_damage if invuln -> cancel; if element&mask && buff -> mul 0.5` |
| Hook enemy HP (post-hit trigger) | SR 1 | YES as event `on_hit_landed(tagged attack)` -> actions (heal, MP) |
| Hook collider prepare/attack (own attack areas) | SR 2 | NO per mod; engine provides the collider lifecycle (age, owner validity, repeat-hit key, submit once) |
| Hook shape registration / observer (enemy positions, guard rect) | SR 2 | NO as data; engine feature "nearest enemy" and "held guard rect" primitives could expose them |
| Hook spawn event (online replay) | SR 1 | NO as data; engine feature: `net_sync cast` primitive (announce + replay) |
| Read local/online, player, alive | all | YES (conditions: local, alive, in_stage, has_equipped) |
| Equipment checks (slot item ids, any of 15 slots, pair, category) | G-A 3, SR 5 | YES (conditions: equipped(item), slot_pair, item_category) |
| Button input (held mask, pressed edge, combo) | SR 2 | YES as trigger: `combo(hold=shield slot, press=rod slot)`; generalized "input:" event |
| Timers / frame counters | G-R ~6, G-A ~6, SR ~12 | EXPRESSIONS (timers declared as named countdowns / tick events `every N s`, `after N frames`) |
| Heal (direct HP store + popup) | G-R 1, SR 1 | YES: `heal amount=<expr> popup` (engine chooses function) |
| Restore MP via 8244E3C8 / spend MP (stats+8) | SR 3 | YES: `mp +/-n` |
| Mastery award (8245D008) | G-R 1, G-A 1 | YES: `add_mastery` |
| Stat buff timed (duration, level lerp) | G-A 1, SR 6 | YES |
| Spawn attack collider (rect, damage, element, repeat window, tag) | SR ~12 call sites of Hit/AreaHit | YES for single rectangles (`attack rect=(x,y,w,h) damage=<expr> element repeat=...`); EXPRESSIONS for region splitting (engine does it) |
| Spell damage formula P+(P/64+.25)*INT | G-R (via 82533878), SR 1 | YES as a built-in function `magic_power(P)` |
| Draw sprite frame (position, scale, flip, alpha, additive, rotation) | G-R 5, G-A 3, SR 2 | YES as `draw sprite=.. frame=<expr> x=.. y=.. alpha=<expr>` |
| Draw with vertex rewrite (warped plume bands, PSX quads, priority-sorted) | G-R 1 (DrawSmoke), SR 2 (DrawQuad/DrawTick) | NO/needs engine primitive: `draw_quad(corners, uv, colors)` could be a primitive, but warped smoke needs loops + trail history |
| Frame-loop animation tables (kHeadLoop, ring/pose tables) | G-A 2, G-R 3 | YES (tables are data; index = floor(t/step) % n) |
| Play sound by cue at x,y | SR 5+ (SoundAt) | YES: `sound cue=.. at=owner` plus cue-at-tick tables (data) |
| Load sprite/sound resource | G-R 1, G-A 1, SR 1 (sound bank) | YES: `resources:` list; engine finds the DLC device, retries |
| Move object (host-simulated actors: knight gravity/walk/slopes, Medusa homing) | SR 2 | NEEDS-LOOPS/state: per-tick update with floor/wall queries, gravity, steering; expressible as a small per-tick script (vars, branches), not as event->action |
| Per-owner state maps | all | Engine concern (variables scoped to caster; arrays of actors) |
| Random numbers | G-R 1 (xorshift for flecks) | YES with `rand()` (determinism not required for cosmetics) |
| Loops over entities/players | SR 4 (6 players, 512 targets, regions, 96 actors) | NEEDS-LOOPS: `for each ally within box`, `nearest enemy within r`; can be offered as built-in iterators/selectors |
| Sin/cos/atan2/hypot/lerp/clamp/floor | all | EXPRESSIONS (a fixed math function set) |
| Network sync (announce + replay + local-only authority) | SR 2 | NO as per-mod data; make it automatic: tag a spell as `sync: cast` and let the engine do announce/replay + `local_only` flags |
| Logging | all | not needed |

Summary table (rolled up):

| Primitive | Count (approx.) | Data-friendly? |
|---|---|---|
| Hook: cast/preload by item index | 4 handlers | yes |
| Hook: per-frame tick | 3 | yes (trigger) / expressions (body) |
| Hook: owner draw | 3 | yes (trigger) / expressions (body) |
| Hook: stat getter + menu summary | 4 + 2 | yes / expressions |
| Hook: incoming damage modify/cancel | 1 | yes |
| Hook: on-hit-landed (enemy HP) | 1 | yes |
| Hook: collider lifecycle (prepare/attack) | 2 | no (engine-owned) |
| Hook: shape observer (enemy/guard rect) | 2 | no (needs engine selector primitives) |
| Hook: online replay | 1 | no (engine-owned `sync`) |
| Heal / MP / mastery actions | 5 | yes |
| Timed stat buff | 7 | yes |
| Spawn attack collider (rect) | ~12 | yes (single) / expressions (formula) |
| Collider multi-region clipping / quad tiling | 3 | no as data (engine) / needs-loops |
| Draw sprite frame | ~10 | yes (+ expressions) |
| Draw vertex-warp / quad rewrite | 3 | no / needs-loops |
| Sound by cue | ~8 | yes |
| Load resource | 3 | yes (declarative list) |
| Host-simulated moving actors | 2 | needs-loops + state |
| Input combo (hold A, press B) | 1 | yes |
| Equipment/state conditions | 8 | yes |
| Random | 1 | yes |
| Loops over players/enemies/regions | ~5 | needs-loops (built-in selectors) |
| Math functions | many | expressions |
| Network sync | 2 | no (engine) |

---------------------------------------------------------------------------
## 6. What looks impossible (or very awkward) as data, and why

1. Raw memory work: all code uses guest offsets (owner+0x8EC, player+0x2C0, stats+8). Data cannot know them; the engine must name them (`pos.x`, `hp`, `mp`, `held_buttons`, `facing_left`) and expose a fixed field catalogue. Anything outside that catalogue is "no".
2. Hooking exe functions the engine does not already hook: collider prepare/attack, shape registration, spawn event, enemy HP. As data these must be replaced by engine events (`on_hit_landed`, `on_player_spawn_event`, `guard_rect`), because only the engine can chain them.
3. Calling arbitrary game functions with chosen args (823C2D80 floor push-out, 82590680 sound bank queue, 82481D60 collider init): data can only name a whitelist of engine-exposed calls (`floor_push(x,y)`, `wall_at(x,y)`, `play_sound`, `load_sound_bank`).
4. Packet/vertex rewriting after 823D2648 (G-R DrawSmoke, SR DrawQuad): reads the queued packet pointer (r3 return, +424 vertices, 40-byte stride) and writes x/y/color/uv. That is a renderer-level primitive; as data it only works if the engine offers `draw_quad` (4 corners, uv, colors) and a trail buffer helper. The 10-strip warped plume needs per-frame loops and a position history (trail of 2*bands+2 samples) with lerp and sin/phase accumulators: realistically a `trail` + `strip` primitive built into the engine, not data.
5. Guest stack-frame trick for Announce (SR:528): an engine detail (calls 8244CA98 with stack args at sp+0x5C/+0x64/+0x6C), must be hidden behind `sync`.
6. Thread safety (3 mutexes, lock order state -> collision lock): the engine must serialize; data must not know.
7. Resource loading edge cases: device discovery DLCnn:, forward-slash path form, retry up to 4x, resource-manager identity per stage ([0x8291D920]) to detect a new stage: all engine. Data should only say "needs sprite X, sound bank Y".
8. Host-simulated entity (Axe Knight) and homing beam (Medusa): per-tick state (x,y,vy,grounded,phase,walked,trails) and branching with queries; possible only as a tiny per-tick script language with variables and conditionals. Event->action alone cannot express "fall until floor, then walk, swing on wall or enemy contact".
9. Table-driven spell playback (13 spells x clips/ticks/quads/events/children): the tables are data already; the per-spell special cases in UpdateEffects (Medusa/Iron/Skull/Fire/Dark branches, SR:800-868) are behavior that must become either generic fields (`hitbox_mode: tick|quads|beam|tiled(n)`) or scripts.
10. Inverse formulas (G-A:306 recovers weapon value W from ATK and STR to show the buff in menus): data cannot invert; the engine should compute menu values from the same `stat_bonus` records with its own known ATK formula.
11. The 0.25 s dt clamp, fractional-frame catch-up, and 60 Hz resampling (G-R:323) are timing semantics the engine should own (`every_tick`, `at_60hz`).
12. Facing logic: two sources (player+0x250 vs sprite mirror) with documented lags; the engine must pick one correct source (`facing_left`).

---------------------------------------------------------------------------
## 7. Quick take (for design)

- About 70 percent of both glyphs and the non-visual parts of the Shield Rod fit an event->condition->action model: cast trigger, timed buff, getter bonus (with expression and conditions), heal/MP/mastery actions, incoming-damage rules, sound at tick, draw sprite frame, resource list, input combo.
- Needed expression set: + - * / min max clamp floor ceil lerp, sin cos atan2 hypot, comparison and boolean ops, rand(), table lookup, a few named built-ins (magic_power, level_lerp, missing_hp_fraction).
- Needed engine primitives beyond actions (to keep data pure): selectors (`nearest_enemy`, `allies_within`, `player_list`), `attack_rect` (with region splitting, repeat-hit key, tag, owner validity inside the engine), `guard_rect`, `floor_push` / `wall_at` queries, `net_sync`, `draw_quad`, `trail`, `loop_anim`.
- Only two features really demand general computation: host-simulated actors (knight, Medusa head) and warped-strip rendering. Both can be covered by a small per-tick script (variables, if, while-bounded loops) or by new engine primitives.
- All three mods keep per-caster state in fixed arrays of 8 with linear scans; as data this is simply `state: per_owner { vars... }`.
