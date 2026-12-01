# CVHDmods in-game item test (2026-11-23, HoD proxy session)

Dev proxy md5 28384b84, copy recomps\wrexxial\game_itemtest, test level work\itemtest\make_item_level.py (chest room + Death at x0.02 HP + boss chest, Play's chapter 32).
Items came from chests, the chapter was cleared and saved, gear was equipped outside the stage, then the level was replayed.

All four features worked (hodmods\hodproxy.log):
- arma-custos: casts at level 1 (+10.0 STR) and level 2 (+11.9 STR), 60 s, the buff ended on time.
- refectio: 64.1 HP over 20 ticks (level 1), 76.4 HP (level 2).
- familiars: Bat 17 power, Demon 27-32 power with elements 100/200/400, Ghost picked its own targets for 25-30 power. Sword came on but no attack was logged (not checked further).
- shield-rod: Knight Shield spell 10 MP, Iron Shield spell 20 MP; a second cast while one is active is refused and costs no MP.

Facts:
- A glyph chest opened by a character who can't use glyphs (row mask 0x20 = Shanoa only) gives Treasure (2000G). That's the game's normal can-use check, not a bug.
- Save backup with all items: work\itemtest\save_backup\2026-11-23_items_all (README has the restore steps).

Visual problems the user saw (not looked into yet, probably the Mod Loader's built rows or resources, not the proxy):
- The Shield Rod's normal attack shows Alucard's bare punch (no rod swing). The guard + attack cast works.
- Shanoa's Refectio and Arma Custos casts are invisible: they heal / buff (log + HP) but nothing is drawn.

## Investigation (HoD proxy session, offline, no game run)

### Shield Rod normal attack = bare punch: likely cause in the weapon row (Mod Loader, make_hodmods.py:667)
- The rod row's recipe has `"fill": [[0x54, 64, 0xFF]]` ("no sprite for any character but Alucard"). The per-character
  sprite bytes are 0x54..0x7F (44 bytes; Alucard = 0x5B). Bytes 0x80..0x93 (128..147) are 0 in **every** row:
  all 135 rows of data/player/weaponset.dat and every official DLC row (dlc03, 04, 07, 15, 16 checked). The fill
  writes 0xFF over those 20 bytes too. The built row differs from the Mace (row 65) only in the intended fields plus 128..147.
- Proposed fix: fill length 44 (`[[0x54, 44, 0xFF]]`), plus test_recipes.py:102. Then rebuild the mod (sha256 changes).
- Not proven in game: nothing names what 128..147 hold. A fill of 0xFF there is the only thing in the row no
  official weapon has, and a weapon field the game can't use falling back to the fist fits what the user saw.
  Test: replay chapter 32 with the fixed row and the backed-up save.
- Checked and fine: weapon type 11 (as the Mace), Alucard mask 2, sprite id 27 at 0x5B -> P_ARSW1B.OPD / T_ARSW1B.CSR,
  both served by the redirects (new files).

### Glyphs invisible: their art was never built (expected with what exists)
- GLYPHS_PORT.md section 2.1/2.2/2.4: Refectio's art (data/opd/skill/rfx/p_rfx00.opd..., Dana's procedural art without the OoE ROM, Q4
  decided "procedural art") and Arma Custos' art (data/opd/skill/acx/p_acx00.opd..., OoE ROM only) plus the
  owner-draw hook 824476B8 that draws them. None of these exist: the glyphs mod builds only the GLYP rows (cloned from
  Luminatio, element 0) and text, and tools/hodproxy/glyphs.h has no draw hook. So the effects run with nothing drawn.
- To get visuals: (1) Mod Loader recipe(s) for the art (procedural Refectio; optional OoE source for both),
  served as new files under the data root; (2) a proxy owner-draw handler per glyph that calls the game's own
  823D2648, registered only when the art file exists (proxy session's part).

### RESOLVED 21:2x: the Shield Rod punch
- Cause: the rod's sprite was in the base data folder. The game looks up a DLC weapon's sprite (P_ARSW%02X) in the
  package that owns its WEPN row. Shown in game: with the Mace's sprite id (4, in base) still a punch; with
  P_ARSW1B.OPD + T_ARSW1B.CSR also redirected into package 02 (content:9CF5...58/data/opd/weapon/ar/) it swings.
- Fix (Mod Loader): build those two outputs into dlc:02/data/opd/weapon/ar/. The palette C_ARSW03.COL stays in base.
- The 0x80..0x93 fill fix was not the cause (0x54..0x93 = 16 per-character u32 sprite slots; base keeps the last 5 at 0).
