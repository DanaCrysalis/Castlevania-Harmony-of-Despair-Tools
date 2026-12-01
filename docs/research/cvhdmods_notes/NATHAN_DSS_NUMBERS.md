# Nathan DSS: numbers for the proxy (2026-11-23, from the CVHDmods-port session)

Committed: c50636b (cotm_nathan converters), 46afa61 (cotm_trace summon tracer), 1ca1fbb (leftovers).

Fixed in Dana's code (no build needed):
- Palette bases: gold = 16 (64 levels, blended toward ROM palette 0x456524); white = 80 (16 levels); costume = 96 (rows 96-191).
- kBaseFrames as in Dana's mod; kCastSlot = 35.

Available now from the traces (tools/hodlib/cotm_trace.py, all_traces(rom)):
- Summon core position/scale per tick: x//65536 - 68, y//65536 - 148, sx, sy from the even-id (core) draw,
  offset by Dana's 54-tick cast entrance.

Waiting for the DSS art build (D6, cotm-dss-art, in progress):
- kBodyEffects / kBodyTintable (nathan_palette_layers.split)
- Card art first frame (Card Swap append, 40 frames)
- kSummonCores[10][448] frame numbers
- Particle hitboxes also need resource 80-89 part pixels (cotm_nathan.Resource reads them).

## Update: the DSS art build is done (uncommitted, in review)
tools/hodlib/cotm_dss_art.py build(rom, read, game_read, dive_kick) -> (files, report); report["proxy"] holds:
kBaseFrames 567, kCastSlot 35, kCardArtFirst 567, kBodyEffects (377 layer frames), kBodyTintable,
palette bases 16/80/96 + fire palette row, kMercurySlots, summon first frame 607 (+ enter/float/exit, beam,
effects, shield, Black Dog aura), cores[10][448] (frame, x, y, sx, sy per tick), Salamander and all-DSS first
frames, kMarsSlots, kAllMarsSlots. Also Dana's five generated .h files as text (report["headers"]).
Extra input found: base-game data/opd/skill/uy/p_uy00..02 (Item Crash art), read from the game's own data.

## Proxy formats (from the proxy session, batch 1; nathan.h header has the same text)
nathan-dss.txt keys (proxy 767bcc3: character_id 1..16, martial_art 11..63): player_vtable, character_id, whip_item, mercury_item, venus_item, salamander_item,
pair_text_first (high byte = package x 4, filled by the loader), martial_art; optional net_tag_a/b,
bonus_at_max, mastery_bonus, heart_mp_multiplier.
nathan-dss.dat: "HODNTD1\0", u32 section count, per section u32 id, u32 length, bytes (LE; unknown ids skipped).
  1 = pair menu MP 100 x u16 (a*10+b, Dana kPairMenuMp); 2 = Item Crash costs 7 x f32 (kCrashCost order).
  Art sections: ids to come from the proxy session.

## nathan-dss.dat art sections (proxy batch 2), checked against Dana's headers: all names present, shapes match
3 constants: 14 x u32 (kBaseFrames, kGoldPalette, kWhitePalette, kCostumePalette, kGoldLevels, kWhiteLevels,
  kCastSlot, kAllDssFirst, kAllDssBodyFirst, kAllDssEnd, kSalamanderArtFirst, kCardArtFirst, kSummonBeamFrame,
  kSummonEffectFrames) + kSummonOpacity f32 = 60 bytes
4 kBodyTintable kBaseFrames x u8; 5 kBodyEffects kBaseFrames x u32 (0xFFFFFFFF none)
6 SalamanderBody: u32 n + n x u32
7 pose lists: u32 count, per list u32 id, u32 n, n x (u32 frame, u32 ticks); ids 1..28 in the proxy's order:
  kJupiterFire, kDianaFire, kApolloBomb, kApolloBlast, kSaturnBat, kSaturnBatAttack, kSaturnFire, kNeptuneFire,
  kFireImpact, kApolloBody, kCrashBody, kMarsBody0, kMarsFire0, kMarsBody1, kMarsFire1, kMarsBody2, kMarsFire2,
  kCrashKnife, kCrashAxe, kCrashCross, kCrashBible, kCrashJavelin, kCrashHoly, kCrashRock, kSummonEnter,
  kSummonFloat, kSummonExit, kBlackDogAura (all required)
8 kAllPoses n x (u32,u32); 9 kAllSequences n x (u32 offset,count,ticks); 10 kAllFx rows x 16 u32;
11 kAllBody rows x 16 u32; 12 kWindSlashes[3][4][4] + kWindChargeFrames[4] (52 u32);
13 kSummonEffects[10] + kMovingShieldFrames[3] (13 u32); 14 kBlackDogAuraBounds n x 4 i32;
15 kSummonCores[10][448] x (u32 frame, i32 x, i32 y, u32 sx, u32 sy) = 89600 bytes
New .txt keys: damage_at_max, healing_at_max (default 2.0).
Module only (not in .dat): kMercurySlots, kMarsSlots, kAllMarsSlots, kAllBounds, kSummonParticles, kSummonTicks.
Notes: kSummonCores entries before a summon's core appears are {0,0,0,256,256} (frame 0 = no core; the proxy
must not draw frame 0 there). kAllSequences[0] is {0,0,0}.

## Proxy batch 2 answers (2026-11-24)
- damage_at_max stays out of the .txt (module only); the writer refuses it.
- Batch-2 keys: whip_weapon 1..65535 [145], card_render_list 0..15 [6], card_depth 0..1e6 [60000], healing_at_max 1..10 [2].
- Duplicate section ids now refused by the proxy (1-2: feature off; art section: art off). Mirror this in
  nathan_dss_data.read_data once batch 2 is committed.
- kAllFx/kAllBody values deliberately unchecked (an id outside kAllSequences gives frame 0, as Dana).
- Whip-clip hooks install only with the art (sections 3-15), so the Nathan package must ship the art build's whip
  .opd (p_wpf0-2) together with the art sections: same recipe, never one without the other.

## card-icon settings (proxy, tools/hodproxy/cardicon.h, uncommitted as of 2026-11-24 ~01:30)
<HOD_FEATURE_DATA>\card-icon\card-icon.txt, decimal "key number" lines:
  card_frame      required 1..65535: the card icon's frame in data/opd/menu/p_ui_equip0.opd where opd-append-art put it (Dana 180)
  card_dim_frame  required 1..65535: its dimmed frame (Dana 181)
  character_1, character_2  optional 0..31 [0]: 2 when Familiars is on, Nathan's character_id when Nathan is on; 0 = none
Enable HOD_FEATURES "card-icon" and write the file whenever Familiars or Nathan is on, with the frames installed.
Our side still to build: the opd-append-art recipe (Dana core/tools/equip_card_icon.py, art core/art/equip_slot/
card_slot_icon_source.png) and the loader wiring that writes this file.

## Overnight decisions 2026-11-24 (user asleep; plan session chose, for the morning report)
- Menu art: ui_face11 uses a fixed frame mask (positions only) from the 10-panel result, so it doesn't depend on
  which DLC characters a player owns (base panels alone gave a visibly worse panel).
- Card icon: find step so Familiars and Nathan share one icon (second build finds the frames).
- Recipes: def-clone also sets the sprite path +0x7C (nathan/p_nathan) as Dana; ID 12 / name Test12 (one package for
  Nathan, user Q1); package 16's subweaponset left out (no hunter rows); copy Dana's row-tail word handling in
  append mode (byte equality; RE pending); table-bits stays lenient on rows that already have 0x800.
- Host library: table right after the image (0x83740000), in the free gap 0x836B0000-0x83800000; four .nathan
  functions forced. In-game check pending for the thunk reserve next to .nathan.

## N2 in-game spike PASSED (2026-11-24 01:36-01:42 KST, game copy recomps\wrexxial\game_nathanspike)
Package HoDGameMod_63 (loader-chosen number; text byte 0xFC), proxy dxgi.dll b2a13273, host library from
playermodule.build. Seen: proxy "modules: registered data/player/dlltest12.dll", runtime "Registered recompiled module
dlltest12"; Nathan Graves listed as the 12th character with Dana's portrait; colour picker shows his CotM sprite in 8
costumes; Chapter 1 loads with his HUD face (g_face11), 300 HP / 100 MP; walks; whip swings full length. No errors in
the log; no thunks in his module. Not checked: equipment menu, whip hits on enemies. Captures: work/nathan_spike/cap_*.
Menu art change since: stores only 131 removed positions (no frame outline), rest from the base game's 5 panels.

## Nathan chest test level (2026-11-24 03:03-03:20 KST, recomps\wrexxial\game_nathanmod, loader-built setup)
work/nathan_itemtest: 200x80-cell level (old 114x36 was under the 120x68-cell camera view and jumped). 22 chests:
20 cards, Hunter Whip, Tackle; Death at 2% HP. Seen: features on (nathan-dss 19, card-icon 6, familiars), camera
scrolls smoothly, chests open with RT (left mouse in mnk mode) and drop soul orbs, Card Swap afterwards cycles many
distinct cards on both sides (Dana's art) -> chest cards are collected. Not checked: Hunter Whip / Tackle pickups by
name, clearing Death to keep the items.

## Catacombs spikes (proxy session, ~03:30 KST)
- S2 PASS: unchanged DLL_Region (Legion) clone in clone slot 0x87900000 as a stage boss: fought, died, boss chest,
  Success, Results. No P2 needed. Not seen: a boss HP gauge on screen (needs a human look).
- S1 PARTIAL: dllshotCerbs registers in the boot burst and the boot shot scan registers it (code_base 0x87A10000);
  but an AI request for shot (11, 0x4068) from a test clone creates no shot (legion body (11,101) works). RE pending:
  how Dana's Cerberus requests shots / where 82486CC8 takes the registry key.
- Side note: build_package's proxy sync removes player-module host libraries not installed by the editor/loader
  (only hand-built test copies hit this; players' come from the loader).
- S1 PASS after all (~03:45): registry key from the shot module's info function (info+0 class, info+4 id);
  moduleclone's SHOT_ID patch is exactly that li r7 -> (11, 0x4068). Dana's Cerberus requests (0xB, 0x4068). The
  earlier "no shot" was missing art (p_Cerbss.opd); with placeholder art the request fires and hits. Gauge: stock Death
  in the same level shows no HP gauge either -> not the clone. game_nathanmod holds test-only Legion art in
  HoDGameMod_63/data/enemy/DLL_Cerbs/ (remove before a real install there).

## For the final review: inconsistencies found while writing MARKUP_AND_BUILD.md (docs/MARKUP_AND_BUILD.md, 2026-11-24)
- hodmod.py top docstring out of date (missing needs/resources/packages/all_or_nothing; host-module-func gate is the
  code-patch capability for all host-* targets).
- resources.parse: non-empty "make" says "converters are not in this Mod Loader yet" though make stays empty by design.
- hodmods.py:191: an added mod naming any feature is refused as "changes the game's program code" even if it doesn't.
- Capability texts don't say release installs can only run plain data/ overlays, module data writes and standalone
  packages (redirect-needing things need the dev proxy).
- "safe" and "local-only" behave the same (both out of the set code).
- Resource recipes are fixed to the built-in ports (no generic converter for authors).
- MAX_ENTRIES = 64 counts every zip entry (incl. hodmod.json, folders).
- Packages can't number above 63 (max_package default) though the game allows 99.
- text-bank works only in package makes (not an overlay recipe).

## Catacombs in game (proxy session, ~04:10 KST, recomps\wrexxial\game_catacombs, dev install hash unchanged)
PASS via the loader: 7 dllshot + 3 enemy modules registered, no guard notes; .hodchapter installed as ch 12 / pkg 20;
bomber walks/throws/explodes; worm hangs + poisons; chests give souls 116-118 (Soma) and the Orb (Charlotte); Cerberus
(placed on the floor) wakes, walks, leaps, orbs -> bolt columns, takes damage, dies, boss chest gives 117, Success;
mod off -> loader refuses with a clear message.
FAIL: (1) test level placed Cerberus at Legion's float y (module sets floor = placement y) -> fix level (y = FLOOR_Y)
and consider a floor probe in the module; (2) game opens data/enemy/DLL_{PWorm,SBomb,Cerbs}/p_*c.opd (moduleclone's
FCcommon renames to missing paths, Dana's R. Fireball fix) -> check soul/spell effects.
Not seen: small worms, Cerberus's laser, sounds, casting souls/Orb, Compendium entries. cotmmodule logs too little.
