# CVHDmods plan: overnight summary (2026-11-24, ~01:10-05:45 KST)

All local commits; nothing pushed. No questions were asked overnight (user's rule); every choice made is listed below.

## Status of the plan
- SotN mods (Glyphs, Shield Rod, Familiars): done before tonight; Familiars timing checked tonight (60 fps).
- Nathan (Dana's Nathan Graves, CotM DSS cards): DONE and played in game through the real Mod Loader.
  Selectable as character 12, his sprite/HUD/portraits/8 costumes, DSS on, paid swings, Card Swap (all 20 cards),
  Uranus summon, heals, Saturn ghost, held spin, sub-weapon throws with Pluto+Manticore half cost, Enchanted card icon
  (Nathan and Alucard), chest drops (bigger 200x80 test level: camera steady, cards collected).
  Not seen in game: card drops from enemies / Hard boss chests (too long to farm), Black Dog aura contact, saves with
  the mod off.
- Catacombs (Chapter 14, Dana's CotM enemies): BUILT and played in game through the Mod Loader with a test chapter
  (.hodchapter). Bomber walks/throws/explodes; worm hangs/poisons; chests give souls 116-118 and the Lightning Orb;
  Cerberus (on the floor) wakes, walks, leaps, orbs -> bolt columns, dies, boss chest, stage clear; mod off -> refused.
  Not seen: small worms, Cerberus's laser, sounds, casting the souls/Orb, Compendium entries.
- MARKUP_AND_BUILD.md (the .hodmod guide for other people's AIs): written, checked against the code; its minimal
  example passes the loader's own parser and check.
- Final reviews (high + max, after the plan was built, per the user): DONE. Nathan path and editor+docs: rounds 2-3
  clean; Catacombs: rounds 4-5 clean; the proxy session's own: rounds 4-5 clean. Majors found and fixed included the
  dev-proxy mark, Cerberus preloads, editor Play not checking needed mods, the guide's safe-testing advice, a slot-clash
  rule, the bomber's explosion surviving its death (Dana's bug), Pluto+Serpent/Manticore MP handling (proxy session).

## Decisions made overnight (please check)
1. Reviews paused while building, run at the end (user said so).
2. Menu art: the face-panel frame no longer depends on owned DLC; only 131 removed positions are stored (the first
   version stored a full mask that outlined the game's frame art; fixed).
3. Card icon shared by Familiars and Nathan (find step).
4. Nathan recipes: ID 12 / name Test12, sprite path set, package 16 left out of permissions, Dana's row-tail words.
5. Catacombs: took every recommendation in docs/research/CATACOMBS_PORT.md §8 except Q2.
6. Catacombs test level and the cotm-enemies mod are built with our names (DLL_PWorm, DLL_Cerbs, DLL_SBomb) in ten
   reserved clone slots; FCcommon paths left missing on purpose (Dana's R. Fireball fix).

## Needs the user
- Q2: the stage designer's original Catacombs .hodchapter (ask Dana, and the designer's permission to publish it
  rebuilt). Until then only our own test level exists.
- CHANGELOG: CVHDmods text is kept out of CHANGELOG.md; collected in CVHDMODS_CHANGELOG_PENDING.md for a decision.
- Hand-back to Dana: docs/research/DANA_HANDBACK.md is written; sending it / pushing is the user's call.
- Push: nothing is pushed.
- Not for the 0.4.1 release (release/0.4.1-alpha); everything needs the dev HoD proxy (release proxy unchanged).

## Where things are
- Notes: NATHAN_DSS_NUMBERS.md (all results), HOD_PROXY_FINAL_REVIEWS.md (proxy session), CVHDMODS_CHANGELOG_PENDING.md.
- Test copies: recomps/wrexxial/game_nathanspike, game_nathanmod, game_nathandss, game_catacombs (dev install
  hashed unchanged every time).
