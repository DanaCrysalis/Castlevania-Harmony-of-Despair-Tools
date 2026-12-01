# Bosses outside their own chapter: what each one needs (2026-11-29)

Status: Legion's real bug is found, fixed in the clone engine and game-tested. Every custom enemy can now be the
stage's boss or not (§5). Game-tested 2026-11-29: DLC boss clones as mini-bosses, a DLC clone made a boss, a Dullahan
copy made a boss, Gergoth (keeping the floor) and Puppet Master copies as mini-bosses. Menace, Brauner and Death copies
use the same path, not yet tried in game. Gergoth's falling version works in an editor-built level [game]. Astarte and
Dracula copies work as bosses [game, 2026-11-29] (§5).

Sources: reverse engineering of the generated code (exe and DLC modules) by four Opus passes. Their full notes are in
the group's side-session-notes folder: `boss-re-legion.md`, `boss-re-gergoth.md`, `boss-re-others.md` and
`boss-re-intro.md`. The game tests used `bt.py` in that session's scratchpad. **[game]** marks results seen in game,
**[seen]** results read in code, **[inferred]** conclusions not yet checked.

## 1. Rules every boss shares (exe)

- **"The boss" is the first boss-flagged enemy created.** The spawn function `0x8224C478` stores it in the enemy
  manager (`[0x8291D8F4]+652`) when that slot is empty and the new enemy's `+0xEC` boss byte is set. The stage placer
  spawns placed enemies at load in file order, so it is the first boss in the level's enemy list (after the solo/co-op
  gates). [seen, game: the slot holds the first Legion; it stays 0 with two mini-boss Legions]
- That one enemy gets the stage-start intro (the camera pan and `data/menu/target.dds`, HUD state machine
  `0x82479998`), and its defeat clears the stage (`0x825950B0` checks its `+467`). It also makes the boss chest appear
  (message 533 through the gimmick manager `+168`). A second boss in the level never clears the stage, but still
  plays its own boss music. [seen]
- **The pause map's boss icon comes from the level's Boss room setting** (the minimap marker), not from any enemy. It
  can point at any room, so a decoy room works today. [seen]
- **There is no chapter or stage-id check in any boss.** No boss looks up a gimmick by name, except Puppet Master's
  PushBox test (below). [seen]
- Boss flags in the live object (DLC modules, `ENEMY_AI.md` §4.1): `+61` "is a boss" (read only through the s12
  getter, vt+48), `+62` boss start (music), `+63`/`+65` on defeat. They are set by the boss's own code while the game
  runs; they are not level data.

## 2. Per boss

| Boss | Class / module | Works in a custom level? | What it needs |
|---|---|---|---|
| Legion | `DLL_Region` | **Yes** [game] | A room it can float in, with its parts in reach. Its 9 corpse parts break on hits (falling bodies, sound 299), and its core opens when the front part (part 8, layer 1) breaks. **Clones with "only my AI" were broken (fixed, §3).** |
| Beelzebub | `DLL_PsBeel` | Yes [game: loads and stands beside a Legion clone] | A room. Only one of the four stock DLC bosses per stage (one code address); clones do not count. Its placement flags `0x140C0004` are not decoded. |
| R. The Count | `DLL_FcDracula` | Likely yes [seen] | Solid walls on both sides of his room: he measures it with floor and wall probes. `DLL_FcDraPet` also has the boss byte: keep it after him in the enemy list. |
| Ryukotsuki | `DLL_Ryukotsu` | **Only near x 3700-4200 px** [seen] | His vanish spots and steps are fixed world x values (`0x8BF13138`: 3724 + n × 62.3, ranges 3880-4170, 3710-4180): his room must cover them. |
| Gergoth | `fafni` (exe) | **Not without his tower** [seen] | See §4. |
| Puppet Master | `puppet` | Likely yes [inferred] | Its iron-maiden grab checks for a PushBox gimmick near a player (`0x82395468`) and seems to skip a player covered by one: PushBoxes are optional cover. The grab is not yet tried in game. |
| Menace, Brauner | `last`, `brau` | Yes [seen] | A room. |
| Astarte | `asyu` | Yes [game] | A room, with the floor cell under her in that room: she wakes, at any distance, only when a player is in the room of her floor cell (her wake test 0x82266250 reads the room at her ground point +0x58/+0x5C). A floor in another room or none and she stays a picture, unhittable [game]. |
| Death | `death` | Yes [seen] | Keeps within the map size (`0x82592800`). |
| Dracula | `x1dr00` → `x1dr01` → `DRA3` | Yes [game: a copy as the boss, all three forms beaten, the boss chest] | A room. He wakes when a player is in his room and within 192 px across (his first form's intro reads the room 60 px above his floor: Enemy Maker's decoding, seen by the user). His second form plays the second boss track (`bgm_extra`). `DRA3`'s globals are not traced. |

## 3. Legion: the "parts break but nothing falls, no core" bug

**The user's report:** the 9 parts have hitboxes and can be broken, but no falling animation plays, the heart is never
revealed, and the core keeps spawning dead men with no hitbox.

**What happens [game]:**
- The stock Legion works in a custom level. When a part's HP reaches 0, the game's per-box "died" callback (s32
  `0x8BF13810`) sets bit i of `+0x44C0`. On the next frame, Legion's own think `0x8BF12548` calls its break routine
  `0x8BF13308(this, i)` for each of the 9 parts. That routine plays the break, the falling bodies and sound 299,
  marks the part done in `+0x44C4`, and for part 8 shows the core layer (layer 0, byte +0x29) and so its box.
- An Enemy Maker clone with **"only my AI"** (replace mode) runs the AI engine instead of that think, so the break
  routine never ran. The part boxes still vanished (game side), but nothing fell, the core stayed hidden with no
  box, and the AI went on shooting "legion body" minions. Reproduced in game: bits `0x6` set, done stayed `0x0`.

**Fix (`hodai_engine.cpp`, `enemyclone.PART_BREAK`):** in replace mode the engine calls the clone's own
`0x8BF13308(this, i)` for i = 0..8 before the AI each frame, as Legion's think does. The call is checked by its
signature, as the turn function is. **Game-tested:** done follows bits (`0x6`), and after part 8 broke the core layer
showed (`+0x29` = 1). Clones built before this need **Build modules** again: the engine version changed, so the
Enemy Maker flags them.

**Ruled out:** the placement flags (Legion decodes them into part and core HP fractions, `0x8BF117E8`: `0x25025` =
25 %, 0 = 20 %), the stage def, the boss room, the class name and the shot ids.

## 4. Gergoth (Chapter 1)

- **The fight [seen]:** below 75 % HP he stomps (state 12): a ray down finds the floor he stands on and sends message
  519, which breaks a fafniFloor. Then he falls (state 13), breaking every floor below, until his feet reach
  **y ≥ 1968** (hard-coded) on plain ground. That sets `+0xF3C1` ("fall done"). While it is 0, his HP is clamped to
  50 % in four places and his death is blocked. Some attack and turn tests also use the Chapter 1 tower's x values
  (3100/3530, 3280/3360/3320).
- **In a custom level without the floors** he drops to the ground at once, then stomps forever below 75 % and stays
  at half HP: he can't be beaten. The level check now says so. [game: HP written to 30 % snapped back to 50 %, "fall
  done" stayed 0]
- **Falling version [game, 2026-11-29]:** a copy of the Chapter 1 rebuild (`projects/ch1_remake.json`, the editor's
  own level: tower, 5 fafniFloors, Gergoth) played as an editor level, players started in his room. At 70 % HP he
  stomped (state 12), fell through every floor (state 13) from y 333 to y 1890 with the floors breaking, "fall done"
  turned 1, and he fought on at the bottom. HP written to 2 % then stayed (no clamp). The recipe:
  - build his tower at Chapter 1's coordinates, walls about x 3072 and 3536-3600;
  - place him at world x 3312-3360 (editor x 6624-6720), flags 0, params 0;
  - place up to 5 fafniFloor at x 3088 with params `00000000`, the top one within 100 px under him; leave their cells
    empty, because each floor writes its own solid row;
  - put plain ground at y 1968 or lower under the last floor;
  - make the room cover the whole shaft.
  Ch1's own placements (`library/stage00_00`): floors at y 364, 816, 1200, 1584, 1776; boss doors at y 1664/1856.
- **Non-falling variant:** a base-game copy whose `+0xF3C1` starts at 1 (his constructor `0x8228E608` stores 0).
  That skips the stomp and the clamps [game, 2026-11-29: HP stayed at 30 %]; the death block too [inferred]. Done:
  the Enemy Maker's "Breaks the floor it stands on" off, written by the HoD proxy (`poke ... F3C1 01`, §5). The tower
  x tests stay, so his wall reaction in state 17 fires at the wrong places away from x 3100-3530 [inferred].

## 5. Mini-bosses (non-boss variants), bosses made from normal enemies, and trick bosses

- **The setting:** the Enemy Maker's "Counts as the stage's boss" on every clone (`clone.boss`) and base-game copy
  (`boss`), kept only when unlike its base. The Level Editor's Custom enemies dialog has **Mini-boss → Make and add**
  for the four DLC bosses and the five base-game bosses.
- **DLC clones:** `enemyclone.clone_fixes` patches the module's one boss getter (s12, `lbz r3,61(r3); blr`, the only
  reader of +61 in all 42 official modules) to `li r3,0` or `li r3,1`. A mini-boss never takes the boss slot [game:
  two mini-boss Legions]. A clone made a boss (`-DHODAI_MADE_BOSS`) also gets the events its own code never sends
  (`hodai_engine.cpp`): +62 (boss music; the stand-in latches it) once +544 == +545, and +63/+65 once +64 (dead) is
  set; +65 goes to the exe's +467, which the stage clear reads [game: an Axe Armor clone took the slot, its music
  started in its room, it died with +63/+65 set and the boss chest came].
- **Base-game copies** (HoD proxy, `poke` lines in `hodmods/baseclones.txt`, written at the copy's factory: the
  spawn's r28 at its factory call 0x8224C6A0 is the placed name's hash): `EC 00` on the five bosses (a mini-boss),
  `EC 01` on any other class (made a boss: the proxy's think also sets +467 once +466 is set, as exe bosses do on
  defeat), `F3C1 01` on Gergoth (his fall done: no stomp and no 50 % clamp; his constructor 0x8228E608 is the only
  writer of 0) [game, 2026-11-29: a Dullahan copy took the slot and cleared the stage; Gergoth and Puppet Master
  mini-bosses had +0xEC 0 and no slot; the Gergoth copy kept 30 % HP]. A mini-boss copy gets normal-enemy HP scaling
  (the HP setter 0x82240538 reads +0xEC). The bosses' copies are data only (no AI, colours or gravity).
- **Astarte and Dracula copies** [game, 2026-11-29]: Astarte (`asyu`) is data only like the others, her record copied
  from the Pyramid Map Pack's EnemyParam01.dat record 0 (`customenemies.BASE_GAME_DLC`; the DLC is needed where the
  package is built or installed). Dracula's placed `x1dr00` is an invisible controller whose first update builds his
  three forms with their own records (50-52), so a copy keeps base stats (`BASE_GAME_BASE_STATS`); the proxy gives each
  copy its block of three net ids at its factory (the spawn does it by name for the stock one: `+0xF3A4` = manager
  `+0x288`, counter += 3). Tested: an Astarte copy boss beaten (+467), a Dracula copy boss with all three forms beaten
  (the controller's +467, the boss chest came). Dracula wakes on room plus proximity: his first form's intro reads the
  room 60 px above his floor and needs the player within 192 px across (Enemy Maker's decoding, docs/research/ai_copies/
  x1dr00.md; seen by the user, not measured), so the Astarte floor-room check doesn't cover him.
- **The boss chest:** the stage clear sends message 533 to the level's boss chest (a treasureBox of style 4, gimmick
  manager +168); the stage ends when it is opened. With no such chest the boss dies and nothing comes [game]. The
  level check flags it.
- **R. Grim Reaper, R. Queen Medusa, R. Mummy Man, R. The Creature** (Chapter 10) are not bosses to the game (only the
  base constructor's +61 store); a clone of one can be made a boss like any normal enemy.
- **Clones in clone slots don't share the stock bosses' code address:** a Legion clone and a stock Beelzebub ran
  together with no crash [game]. The level check no longer counts clones toward that rule (variants still count).
- **Trick bosses:** the intro, the Boss tag and the stage clear all follow the same boss slot, so data alone can't
  split them. Possible later:
  - the pause-map icon in a decoy room (Boss room setting, works today);
  - a hidden boss with no intro: no boss placed at load, the real boss spawned later by an enemySwitch [inferred];
  - a decoy that gets the intro while the real boss clears the stage: two placements of one clone module sharing a
    "real boss dead" flag (native code in the clone).
