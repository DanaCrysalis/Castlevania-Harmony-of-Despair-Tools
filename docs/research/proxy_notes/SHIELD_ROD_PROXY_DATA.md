# Shield Rod port: the proxy's settings and data files (for the Mod Loader recipe)

From the HoD proxy session, 2026-11-23. Source of truth: the header comment of `tools/hodproxy/shieldrod.h`.
Feature id: `shield-rod`. Both files go in `<HOD_FEATURE_DATA>\shield-rod\`.

## 1. shield-rod.txt (settings, the glyphs format: `key number` lines, `#` comments, decimal point)

| key | Dana's value | range | required (default) |
|---|---|---|---|
| rod_item | 0xD3 in Dana's package (use the appended row's item id) | 0..65535 whole | yes |
| rod_weapon | 0xA0 in Dana's package (the appended WEPN row's global index) | 0..65535 whole | yes |
| rod_attack_with_shield | 5 | 0..999 | no (5) |
| buff_frames | 4096 | 60..100000 whole | no (4096) |
| buff_amount | 20 | 0..999 | no (20) |
| share_x | 320 | 0..10000 | no (320) |
| share_y | 240 | 0..10000 | no (240) |
| leech_hp | 8 | 0..999 | no (8) |
| leech_mp | 1 | 0..999 | no (1) |
| leech_invulnerable | 96 | 0..10000 whole | no (96) |
| leech_drain_every | 8 | 1..10000 whole | no (8) |
| leech_power | 30 | 0..9999 | no (30) |

## 2. shield-rod.dat (binary; made from the player's disc + HoD files)

Little-endian, records packed (no padding), in this order. All of it is what Dana's `shield_rod.py header`
(`shield_rod_balance.h`) and `build_shield_sotn.py` (`shield_rod_sotn_trace.h`) emit, as binary instead of C++.

```
header   char magic[8] = "HODSRD1\0"; u32 version = 1; u32 count[11]   (counts of sections 0..10)
0 shields      exactly 13, by spell order Leather, Knight, Iron, Axe Knight, Herald, Dark, Goddess, Shaman, Medusa,
               Skull, Fire, Alucard, Alucart. Dana: kShields.
               u32 item; u32 sprite (P_ARSH%02X, <= 0xFF); u32 spell (= its position); f32 mp; i32 power; u32 element   24 B
1 axe knight   exactly 1. Dana: kAxeShieldFrame, kAxeWalkFrames[4], kAxeSwingFrame, kAxeAfterFrame, kAxeWalkBox[4],
               kAxeSwingBox[4]. u32 shield_frame; u32 walk[4]; u32 swing; u32 after; i32 walk_box[4]; i32 swing_box[4]   60 B
2 notices      exactly 13 rows by spell (a row a spell never shows: zeros). Dana: kSotnNoticeFrames.
               u16 frame[6] (ATK, DEF, INT, fire, thunder, dark)                                            12 B
3 quads        Dana: kSotnQuads. u16 frame, mode, priority; i16 xy[8]; u16 uv[8]; u32 color[4]; u16 width, height; u8 role   59 B
4 ticks        Dana: kSotnTicks (bool visible -> u8). i32 x, y; i16 scale; u16 frame; u8 visible; u32 first; u16 count, phase;
               i16 scale_y, rotation, hx, hy; u8 hw, hh; i32 move; i16 angle                                37 B
5 clips        exactly 26 = spell*2 + facing (1 = left). Dana: kSotnClips.
               u32 first; u16 count (>= 1); u32 event_first; u16 event_count                               12 B
6 events       Dana: kSotnEvents. u16 tick; u32 factory                                                      6 B
7 children     Dana: kSotnChildren. u8 spell, facing, variant, function; u16 start; u32 first; u16 count (>= 1)   12 B
8 sounds       Dana: kSotnSounds. u16 tick, id (the cue played is "SE_SR_%04X" of the id)                    4 B
9 tracks       exactly clips + children (26 parent tracks, then one per child). Dana: kSotnSoundTracks.
               u32 first; u16 count                                                                          6 B
10 art         Dana: kSotnArt. u32 sprite, frame; i32 pivot_x, pivot_y, origin_x, origin_y                   24 B
```

The proxy checks at load, and refuses the whole file on any failure (one log line says which):
- the size equals 56 + sum(count x record size);
- the fixed counts are right;
- shields[i].spell == i;
- every first + count lies within its table (tick -> quads, clip -> ticks and events, child -> ticks, track -> sounds).

Not in the file: Dana's kShieldSounds list. Its cue names are computed from the ids. The bank must hold a cue
`SE_SR_%04X` for every id in the sounds table, plus 0x634 and 0x64B (the Axe Knight's landing, steps and swing), as
Dana's `build_shield_audio.py` makes it.

## 3. Sound bank

The feature itself queues `D:\data\sound\SE_SHIELDROD.xsb` and `.xwb` (kinds 1 and 2) through 82590680, and kicks
82590878 once per stage. So serve both files as M1 new files at `data/sound/SE_SHIELDROD.xsb` / `.xwb`.

## 4. Hooks the feature takes (so the loader's notes can list them)

- **Own hooks:** 82450658, 824519C8, 824526D0.
- **Shared hooks:** 82451AA8, 8245D9A0, 8244BF10, 824476B8, 8244CA98, 82246DF0, 823C4C40.
- **hubcore:** 823C5098, 823C4EC8 (the collision lock and the request guard).
- **Thunks:** two (the colliders' prepare and attack), so 824823A0/824827F0 are not hooked.
