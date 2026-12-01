# nathan-dss proxy port: work state (HoD proxy session)

Design: docs/research/NATHAN_PORT.md (sec 4: hooks; sec 5: data). Dana: work/cvhdmods_dl/x/CVHDmods-main/mods/nathan/src
(nathan_dss_damage.cpp = exe handlers; *_guest.h = module helpers whose block layout the proxy reads).

Decisions:
- Proxy hooks = E1 spawn 8244CA98 (10), E2 owner draw 824476B8 (10), E3 frame draw 823D2648 (own), E5 heart 8245BCA8,
  E6 whip clips 823D31C8/823D4098 (+ scope 824699B8/82469D18 unless module marks the sprite), E7 823C90C0, E8 823E4AB0,
  E9 823ED2E0, E10 82484918, E11 8245D008, E12 8245D9A0 (10), E13 8244BF10 (20). NOT in the proxy: collider
  prepare/attack (X1: module stubs), DEF 82451AA8 / STR 82452658 (X2/X3: module), row lookup 8246D8E8 (X5), weapon
  flags 8246C408 / whip hit 8246F5C0 (X4). E4 (costume palette 82412880/823D7170) only if row 7 can't work.
- Module block layout = Dana's (DssState at player+844 (52 B), attribute 1016, hold 1020, whip flags 1024, whip dmg 1028,
  swap 1032.., action 1056, kProgress 1536.., kPairLevel 1580, kMasteryCarry 1600, kCardSprite 1088, kSummonData 1280,
  kSummonSprite 1344, kNet 7744, kTackle 7680, kSummonContacts 7856). Pinned by the vtable check.
- Fixes: Alive = HP > 0 (not stats+308); no thread_local (scopes: one game-thread global + thread id); Uranus heal via
  8244E268; E5 one hook (MP before/after, call 8244E3C8 again with the gain).
- Batch 1 (state/items only): E1, E5, E7, E8, E9, E11, E12, E13. Batch 2 (needs DSS art numbers): E2, E3, E6, E10.
- card-icon: user chose Dana's card drawing (Q6, 2026-11-23): 6 hooks, characters 2 and 12, shared with Familiars, after batch 2.

Status: batch 1 COMMITTED 767bcc3 (3 rounds, last 2 clean; harness 43). Batch 2 COMMITTED bc4fbd0 (4 rounds, 3+4 clean; harness 62: run test_nathan.exe <scratch> out/nathan_art_test.dat made by make_nathan_dat.py from proxy.json). card-icon COMMITTED 57b4dad; modules.txt dlltest12 line COMMITTED 4d9c6bc; E4 (82412880/823D7170 costume rows) COMMITTED 491d842 (harness 67; one high round clean). User 2026-11-24: no review rounds until the whole plan is done, then high + max over everything. Shield Rod/Familiars in-game timing DONE: 16.71 ms avg (60 fps) with Sword familiar + 3 Iron Shield casts; DIAG removed, dev dxgi.dll (with E4) in game_itemtest and work/itemtest kit. Proxy side of the plan: nothing open; waiting for new tasks. Batch 2 data from NATHAN_DSS_HEADERS/ (local_c47badf5 notes).
- Batch 2 data: .dat sections 3-15 as sent to the plan session (recorded in NATHAN_DSS_NUMBERS.md). Load checks: a summon
  core frame 0 = no core (Dana draws only when frame && sx && sy); kAllSequences[0] = {0,0,0} (count 0 must pass).
- If playtime is ever ported to the proxy: Dana's offset 0x2474+12*4 uses character_id itself (not -1, unlike equipment/mastery). Today it is module-only (ProgressFrame).

## N3 (2026-11-24, proxy session): Nathan's DSS as module code -- COMMITTED 8266727 (module) + a6a27f2 (proxy X2/X3)
- tools/nathanmodule/: src/ = Dana's nathan_dss.cpp (as nathan_module.cpp) + guest headers, with the port's changes
  (replay flag in the block at +8176, Alive = HP>0, SummonHeal via 8244E268, X1 stubs, X4 in RefreshWhip, X5 refund,
  C2 entity-table targets). nathanmodule.py: headers() / write_headers() / extra() / patch_stubs(); balance header
  from Dana's config carried as constants.
- playermodule.build(..., extra=nathanmodule.extra(header_folder)): extra sources/includes/header define, forced
  functions (836EC160/836EC170) and a byte patch for codegen's copy only (two blr in .nathan's zero tail; the
  installed guest module is unchanged).
- X2/X3 failed the [RE] check (82451AA8 = buff x (armour + c x (getter+0x314 + getter+0x2CC)); 82452658 = getter+0x30C
  + getter+0x2C4): proxy hooks physical_defense (order 10) / attack_value (order 20).
- Block tail used by the port: +8176 replay flag, +8180 whip hit, +8184 flags written, +8188 damage written
  (8176..8192 outside ResetProjectiles' clear; reset by K1/K2).
- Tests: tools/nathanmodule/test_nathanmodule.py (pure + C++ harness 45 + --build); test_playermodule --build passes;
  proxy test_nathan 73, test_hub 57 hooks.
- In game (game_nathanspike copy, 02:12 KST, N2 files restored after): boot OK, 19 nathan-dss hooks on, module
  registered (863 functions), Nathan selected (play_chapter + character 12 via work/nathan_module_n3/pc_nathan.py),
  stage runs, his 8192 block has the vtable, motion table word = owner+0x74, RefreshWhip tracks the hit and took
  the game's rewritten flags (80000002 -> 800200C1) without compounding. NOT testable in the spike (no cards: no soul
  table/permissions): DSS on, X1, X5, C2, heals; the whip hit's +364 read 0 at every sample during swings (the held-
  spin scale needs a check once cards work).
- Dev scripts: work/nathan_module_n3/ (build_n3.py, prepare_ingame.py [--restore], n3_launch.py, peek.py, swing.py).

## DSS in game (2026-11-24 02:20-02:55 KST, proxy session) -- fixes COMMITTED 2dbef11 (module) + f1eda4a (proxy)
Spike: work/nathan_dss_spike/ (build_dss.py = the N2 build_install + 21 card rows, Dana's card/pair texts via
dana_text.py, table-bits on base guardset/subweaponset in the copy's assets, nathan-dss.txt/.dat, the N3 module);
copy recomps/wrexxial/game_nathandss; launch_dss.py (play_chapter + character 12); dss.py (give / pair / keys / peek /
tp / mp / enemies). Cards are given and equipped by memory writes (save +0x3E8 inventory, live owner+0x9C8 +48/+52 and
save equipment +0x28+11*60).
- WORKS: DSS on with RB (F), paid Mercury swing (2 MP, fire 0x100 on the whip flags), Card Swap (Y + left/right/up/down
  cycles the owned cards, the cards drawn over Nathan), X1 (Uranus summon: particles 64, the module's attack handler
  ran ~2400 times through the .nathan stubs; a zombie dropped and respawned), heal via 8244E268 (Mercury + Unicorn:
  +6 HP per paid swing at pair level 9), C2 (Saturn + Serpent's ghost spends MP only with an enemy within 400 px),
  held-spin scale after the fix (68.31 -> 43 while spinning).
- FIXED: enemy position +0x58/+0x5C (Dana read +0x40, 0 for enemies: targets and the Black Dog aura); whip damage
  float +0x110 (Dana's +364 int is 0: his held-spin scale never applied); X5 refund also between updates.
- FOUND for the loader: DLC soul tables are read from data/ITEM/soulset_dlcNN.dat (log: NtCreateFile
  'DLC13:\data\item\soulset_dlc63.dat'), not data/player/.
- NOT VERIFIED: a real sub-weapon throw (B = Shift reaches the game as 0x80, slot 8 holds 0x614, owned, permission
  bit set, but Nathan throws nothing even with DSS off: an N2/spike gap), so X5 only on an artificial MP drop;
  Black Dog aura contacts (no contact callback seen during the summon); summon damage only indirectly.
