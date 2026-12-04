# Discord messages: NEXT = 0.7.3-SUPERALPHA (draft). Each message is under 2000 characters.

(The user: 0.7.3's notes keep 0.7.2's. Messages 2 and 3 are 0.7.2's with the test results. Drop this paragraph.)

## Message 1

**HoD Map Editor and Mod Loader: 0.7.3-SUPERALPHA, an update on top of 0.7.2-SUPERALPHA**

0.7.2 with its new parts tried in the game; the tools are unchanged. It needs the HoD proxy and tools that come with it. **Dana's five mods are not included**; changes to them go to her as patches. Coming from 0.7.1? 0.7.2's changes are in the next two messages.

**Tried in the game since 0.7.2**
- CotM and Rusty (PC-98) item icons show on their items; chained icon overlays on one sheet work.
- Four new characters at once (seats 12-15), each playable; the old compiled Nathan's seat-12 progress is kept.
- `item_slots` sub-weapon characters: the game's own check reads the mask (set directly in the test).
- The Julius host's own whip shows on the whip hold and the Magnes swing.
- `hod.draw` online fix: still works offline; two players online untested.

## Message 2

**From 0.7.2: fixes**
- Scripted mods online: `hod.draw` effects now show in online games. Online the game numbers the players from 32, and the proxy only knew 0-15, so every draw was refused on both PCs. Checked offline, not tried online yet.
- The `air_jumps` modifier no longer stops working after some landings (holding forward, air attacks, hits, leaving water). Game-tested on all 11 base characters and two character hosts.
- Familiar cards from before the Mod Loader are back (Dana's report and fix): Start moves the old cards to their numbers now; copies add up and an equipped card stays equipped. Game-tested.
- Characters on the Julius host show their own whip on the whip hold and the Magnes swing (Dana's report). Tried in the game on the whip hold and the Magnes swing.
- Four new characters fit at once: seat 12 is no longer kept for the retired compiled Nathan. Saves keep everyone's progress. Tried in the game.

## Message 3

**From 0.7.2: for mod makers** (Dana's requests)
- Host characters can have a Character Select voice: `"select_voice": {"bank": ..., "cue": ..., "cue_ja": ...}`. Scripts get the `menu` screen `"select-confirm"`, `"select"` now passes the character under the cursor, and `hod.sound` works in `menu` handlers. Game-tested offline.
- Item icons from Circle of the Moon and Rusty (PC-98) with `rom-icon`; `item-icon-art` takes up to 8 drawings; icon recipes can run more than once on one sheet. Checked on the real files and in the game.
- `item_slots` sub-weapons can name the characters who may use them. The game's mask check was tried in the game; the `characters` key itself only offline.

**Not yet tested online or in the game:** two players online (the online draw fix, the select voice, and 0.7.1's enemy sync, switch groups, statuses, patrol paths, `cast_fire`, music zones). With the online fix, script calls that act on the player (`hod.heal`, `hod.add_status` and others) and `hod.net.send` run online for the first time, untested. Also untested: the `characters` key of sub-weapons in the game.
