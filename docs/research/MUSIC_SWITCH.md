# How the game switches its music (music zones, 2026-12-02)

Static reading of Wrexxial v0.6.0 (Opus). **Not game-checked yet**: the checks owed are at the end. Used by the
HoD proxy's `hod.music` / `hod.music_now` / `hod.stage` (`tools/hodproxy/features.h` `behaviour_game_music`,
spec: `behaviour_api/BEHAVIOUR_API_SPEC.md`, "Music: `hod.music`") and by the built-in game mod **Music zones**
(`tools/modloader/builtin/music-zones/music_zones.lua`, `tools/hodlib/musiczones.py`), which the Level Editor's
Music zones layer feeds.

## The music manager

`M = [0x8291D9D0]`, one per machine (each machine plays its own music).

| Offset | What |
|---|---|
| +4 | state: 2 the stage's bank loaded (the intro: its music has not begun), 3 fading the old cue out, 4 loading the new track's bank, 5 playing; 6-13 the clear / game-over jingles |
| +12 / +16 | the track table: a vector of entries; entry +36 the cue name, +64 the bank name (MSVC `std::string`s) |
| +24 | a `std::map` from a cue name's key to a track index |
| +40 / +44 / +48 | the stage / boss / extra slots' track numbers (set by sub_82599E00 at the stage start from the stage's `bgm` / `bgm_boss`) |
| +52 | the slot being switched to |
| +68 | the playing cue's handle |
| +76 | the track playing (or being loaded) |

## Functions

- `sub_825992C0(char*)`: a cue name's key (FNV).
- `sub_82599228(key)`: the key's track index, -1 none. Every track in `bgmNN_def.dat` (stage music, boss music,
  music packs, a level's own imported music) is in the table, so any of them can be asked for by cue name.
- `sub_82599F08(slot)`: **the switch.** The slot is -1 (stage, +40), 0 (boss, +44) or 1 (extra, +48): the address is
  `M + (slot + 11) * 4`. It does nothing unless the state is 2 or 5. When that slot's track is the one at +76 it
  keeps playing (**the game's own "already playing" test**: nothing restarts). Otherwise it stores the slot at +52
  and fades the cue out (state 3). Bosses call it with 0 when their fight starts; Dracula's second form with 1.
- `sub_825994D0`: the per-frame update. After the fade it loads the new track's bank with `sub_825912B8`, which
  first unloads the music group's banks (`sub_82590788`): **only one music bank is in memory at a time**, so a
  zone's track takes no more sound memory than the stage's own music (a track too large for it is warned about in
  the editor, as for stage music).

## The stage list

`[0x8291D9C8]` +12 is the running stage's index (written by sub_82593438 at the stage start, -1 between stages)
into the list at +0xCC / +0xD0; an entry's name (`char*`) is at entry +0x10, e.g. `stage31_99`. `hod.stage()`
reads it, so the zones script knows which level's zones apply.

## What the proxy does (`hod.music(cue)`)

1. Key and track index from the cue name (the game's two functions). No track: `false`.
2. State not 5 (the intro, a jingle, a switch under way): `nil`, "not now"; the script asks again next update.
3. +76 already that track: `true`, nothing done (the game's own test, ahead of the call).
4. Otherwise it borrows the extra slot: saves +48, writes the track there and calls the switch with 1. Once the
   updater has left state 3 (it has taken the track) the stage's own +48 goes back (`behaviour_music_keep`, after
   each player update). Dracula's own +48 is therefore never lost.

At most 4 calls per mod per frame. `hod.music_now()` answers the cue playing (5), being loaded (4) or faded to (3).

## How the zones use it

- A zone is a rectangle in stage pixels with a cue. When one of **this machine's** players goes into a zone (from
  outside or from another zone), the script asks `hod.music(cue)` until the game takes it or says no such track.
- Standing in a zone does nothing more, so a boss track that started is never taken back. Walking out keeps the
  music. Where zones overlap, the one listed last counts.
- Online: each machine plays its own music; a zone acts only for the players of the machine they play on.

## Known limits

- **A boss starting during a switch.** The switch does nothing outside states 2 and 5. If a boss calls it while a
  zone's switch is fading or loading (about a second), that boss's music call is lost, and a boss that calls it only
  once keeps the zone's track. Level authors should keep zones away from boss rooms' doors. Not seen in game yet.
- **`p.y`** is the position the game draws the player at (feet or centre not yet checked). Zones drawn over whole
  rooms don't care; thin zones might.

## Game checks owed (none run: no game launches for this work)

1. Walk into a zone: the music fades and the zone's track plays.
2. Walk into a second zone with the same track, and back out and in: nothing restarts.
3. A boss whose fight starts right after a zone switch (see the limit above).
4. `p.y` at the feet or the centre (a thin zone at floor height).
5. Online, two machines: only the player who walked in hears the change.
6. Proxy boot check of the build with `behaviour_game_music`.
