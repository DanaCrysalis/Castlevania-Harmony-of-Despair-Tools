# ROM art recipes: generic `rom-sprite` and `rom-sound` kinds (design, 2026-12-01)

Status: design + build (this file is the spec the code follows). Code: `tools/hodlib/romart.py` (readers, ops,
writer), `tools/hodlib/resrecipes.py` (the kind), canned recipes in `tools/hodlib/rom_art/*.json`, tests
`tools/hodlib/test_romart.py`. Modder walkthrough: `docs/HODMOD_REFERENCE_FOR_AI.md` 7.4.

## 1. Why

Every ROM recipe today is a named kind with its inputs and its image work in Python (`ooe-refectio-art`,
`ooe-arma-custos-art`, `cotm-nathan-art`, `cotm-worm-art`, `cotm-cerberus-art`, `cotm-bomber-art`,
`cotm-voice-banks`). A modder who wants "take these frames from the player's Order of Ecclesia ROM" can't: there
is no kind for their art, and adding one means editing our Python. The user's rule (2026-11-30): no code for
specific mods, generic mechanisms that our mods use too. `rom-sprite` is that mechanism for sprite art: the
.hodmod names the ROM, the source frames, what to do with them and what files come out; the loader's converter is
shared by every mod.

## 2. The kind

```json
{"kind": "rom-sprite", "output": "p_rfx00.opd", "params": {
  "rom": "YR9E",
  "sources": {"rfx": {"format": "ooe-sprite", "sprite": "so/p_rbc05.dat", "texture": "sc2/f_rbc05.dat",
                      "palettes": {"at": "0xDA01C", "size": 68, "skip": 4}}},
  "template": {"opd": "opd/skill/rbc/p_rbc08.opd", "csr": "opd/skill/rbc/f_rbc08.csr",
               "col": "opd/skill/rbc/c_rbc08.col"},
  "sprites": [{"opd": "p_rfx00.opd", "pages": "f_rfx00", "col": "c_rfx00.col", "to": "file:data/opd/skill/rfx/",
               "pack": {"pages": [{"src": "rfx"}, {"src": "rfx", "mirror": true}]},
               "palettes": [{"src": "rfx", "index": 1}],
               "frames": [{"src": "rfx", "anim": 0, "step": 0, "only": "unflipped", "dy": 30}, "..."]}],
  "pictures": [],
  "settings": {"feature": "refectio", "values": {"ring_frames": 6, "...": 0}},
  "fallback": {"sources": {"gen": {"format": "png-pages", "pages": ["files/rfx_gen_0.png"]}}, "sprites": ["..."]}
}}
```

One run makes every file of every sprite and picture; as with every resource recipe, each output must be claimed
(an overlay whose target is the output's path, or a package's `make`). Capability: the ROM's (`ooe-convert` for
YR9E, `cotm-convert` for AAME), so the loader asks the player for that ROM exactly as today.

### 2.1 `rom`: the ROM

A game code from the loader's ROM table (one entry per release whose readers are written):

| code | game | source kind | inputs the kind reads |
| --- | --- | --- | --- |
| `YR9E` | Castlevania: Order of Ecclesia (USA) | `nds-rom` | each source's files by ROM filesystem path, palettes by range |
| `AAME` | Castlevania: Circle of the Moon (USA) | `gba-rom` | the whole 8 MB ROM as one range `{offset: 0, size: 8388608}` (sources follow pointers anywhere) |
| `PC98-RUSTY` | Rusty (PC-98, C-Lab), either release | `pc98-hdi` | each source's `.TBL`, `.DAT` and `.RGB` by path (capability `pc98-convert`) |

A PC-98 disk has no game code: `PC98-RUSTY` is the name the resources block's `pc98-hdi` accept entries give the game,
and the release (Japanese, or the English patch: the same art and sound files, in another folder) is the accept entry
whose files' sha256 match; its `folder` puts the paths under the release's game folder, or `"*"` finds each file by
name anywhere on the disk (`PC98_RUSTY_FORMATS.md` 7).

The resources block must take every input from one source accepting that game code (`resrecipes.source_of`,
`hodmod._disc_source`: unchanged rules). The block's sha256 pins (one on every taken file: `resources.py` requires it) are the only version check: a recipe names frame
numbers and offsets of that one release. Another release (EU/JP) is another game code with its own table row,
added when someone needs it; nothing in a mod can name a reader that isn't in the table.

### 2.2 `sources`: named readers over the ROM (and the mod's own files)

| format | ROM | keys | frames are | palettes |
| --- | --- | --- | --- | --- |
| `ooe-sprite` | NDS | `sprite` (an `so/*.dat`), `texture` (its `sc2/*.dat` 4-bit page, 128 wide), `palettes` `{at, size, skip}` (a ROM range; 16-colour palettes from byte `skip`) | the sprite's frame table; `anim`/`step` look a frame up in its animation table | `index` k: the k-th 32 bytes after `skip` |
| `cotm-enemy` | GBA | `enemy` (index in CotM's enemy tables) | the enemy's OAM part frames (tiles LZ77-unpacked from its graphics row) | `index` k: the k-th palette bank its parts use |
| `cotm-sheet` | GBA | `parts`, `script` (part block bounds), `tiles`, `tiles_size`, `tile_base`, `palette` (ROM offsets, hex strings), optional `lz77` | the block's frames (a part with flag bit 0 ends one) | `index` 0: the palette at `palette` |
| `pc98-tbl` | PC-98 | `tbl` (a `.TBL`), `dat` (default: the `.TBL`'s name as `.DAT`), `rgb` (a `.RGB`), `black` (1-15, default the lowest colour the sheet never draws), `origin` (`bottom-center` default, `center`, `top-left`, or `game`: where the game draws each frame, PAGE0 (Rusty) and PAGE1 (her whip) from `exe`, the game's `JO.EXE`, any other sheet at the game's draw point with no `exe`), `exe`, `scale` (default `aspect`: the PC-98's 1.2-tall pixels corrected; `none`, a HoD character's height (`shanoa`, ...), `match` pixels or `factor` x/y: `PC98_RUSTY_FORMATS.md` 4) | the sheet's frames (`frame` n), one image each: `pack` `rows` only; opaque colour 0 drawn as `black` | `index` 0: the `.RGB` (4 to 5 bits a channel), slot `black` = its colour 0 |
| `png-pages` | the mod | `pages`: carried indexed PNGs (`files/...`, 128x128, at most 16 colours) | only `raw` frames (below) | `index` 0: the first page's PNG palette (8-bit channels >> 3) |

`png-pages` is for the fallback (2.7): a mod's own art, carried, written into the same container.

### 2.3 `template`: the HoD container

Game paths under `data/` (`opd/...`) or an official DLC's (`dlc:NN/data/...`): an `.opd` whose first frame gives the
frame head and the part tail, whose first page entry gives width/height/flag, and whose animations (when the sprite
has `anims`) give the animation heads and step tails; a `.csr` whose header (and any bytes after the page) are kept;
a 5-bit `.col` whose header is kept. A sprite may name its own `template`. The template's own frames, pages,
palette and animations never reach the output: only those headers.

### 2.4 `sprites`: what is written

| key | meaning |
| --- | --- |
| `opd`, `col` | file names (`p_*.opd`, `c_*.col`; the col name is at most 11 characters, `c_` + 5 + `.col`: the sprite keeps it in an 11-character palette-name slot, and parse refuses a longer one) |
| `pages` | a stem `f_x` (pages `f_x.csr`, `f_x_1.csr`, ...) or a list of names |
| `to` | `file:data/opd/<folder>/` or `file:data/enemy/<folder>/` (new game files: an overlay claims each) or `package:data/<folder>/` (files of the mod's package) |
| `pack` | `"rows"`: each frame is one image, packed left to right in rows on 128x128 pages (a new page when full); or `{"pages": [{"src", "mirror"}]}`: the source textures kept as the pages, frames keep their parts' page coordinates (an x-flipped part draws from a `mirror` page) |
| `frames` | the output frames, in order (2.5) |
| `palettes`, `rest` | the palettes written (`{src, index, clear0}`: `clear0` makes colour 0 black), then the rest of the 256 palettes: zero (default) or a copy of palette `rest` |
| `boxes` | `{"inset": [ix, iy], "min": m}`: each frame with one part gets the hitbox (x+ix, y+iy, max(w-2ix, m), max(h-2iy, m)); none without it |
| `anims` | `{"count", "default", "set": {"<n>": steps}, "head": "own" or n, "tail": n}`: animation n's steps `[[frame, ticks], ...]` from `set`, else `default`; heads from the template's animation n (`own`, falling back to animation `tail` past its count) or all from animation `head`; every step's tail from animation `tail`'s first step. No `anims`: the sprite has none |
| `frame_count` | optional: refuse a run that makes another number of frames |

### 2.5 Frames

| entry | pack | meaning |
| --- | --- | --- |
| `{"src", "frame": n}` or `{"src", "anim": a, "step": k}` | pages | the source frame's parts; `only`: `"flipped"` / `"unflipped"` keeps those parts (x flip); `dx`, `dy` move them |
| the same | rows | the source frame's parts composed into one image (earlier parts on top); `flips: false` ignores the parts' flip bits; `trim: true` crops to the drawn pixels; then `ops` in order; `palette`: the HoD palette number; `box`: an explicit hitbox `[x, y, w, h]`, or `false` |
| `{"empty": true}` | both | a frame with no parts |
| `{"band_of": i, "band": b, "bands": n}` | pages | horizontal strip b of n of output frame i (one part), as HoD's warped plumes use |
| `{"raw": [[x, y, page, u, v, w, h, flags], ...]}` | pages | parts as given (pages are the sprite's page list) |

Ops (rows): `["move", dx, dy]`, `["flip", "x" | "y"]`, `["tilt", degrees, squash]` (squash vertically, rotate,
nearest pixel, crop: the DS's affine draw as Dana writes it), `["rotate", degrees]` (`tilt` with squash 1),
`["scale", factor]` (nearest pixel), `["crop", x, y, w, h]` (in the image's own coordinates, origin-relative).

### 2.6 `pictures`

`{"name", "to", "w", "h", "scale", "palette": {src, index}, "poses": [{"src", "frame", "x", "y"}]}`: an RGBA
picture, each pose's composed frame scaled by `scale` and drawn with its origin at (x, y) (in unscaled units),
written as PNG (`.png`) or the game's 32-bit ARGB `.dds` (`.dds`). `to` is a full path (`package:...`).

### 2.7 `settings` and `fallback`

`settings` `{feature, values}`: frame numbers a HoD proxy feature draws by. The check (hodmod) refuses a mod whose
feature of that id doesn't state each of these values in its settings, or states another value: the art and the
code that draws it can't drift apart (today's `_glyph_layouts`, generic).

`fallback`: what the kind makes when its ROM is an **optional** source the player hasn't given. Absent: the ROM is
required (an optional source is refused, as today for a kind with `fallback: False`). `{}`: nothing (Arma Custos).
`{"sources", "sprites", "pictures"}`: the mod's own carried art (only `png-pages` sources), written the same way;
each overlay names `res.<source>` ready/absent in `enabled_if` as today. `note` (optional, 1-120 plain characters): what the
no-ROM art is, in the mod's words; the Mod Loader's description of the mod shows it (`resrecipes.fallback_note`,
audit A8). Its outputs may be a subset of the ROM
run's. A recipe with a fallback makes `file:` outputs only (the loader takes a package's files only from a required
source).

## 3. Validation

All in `resrecipes.parse("rom-sprite", p)` (so the Mod Loader's check, the editor and `make_hodmods` refuse the same
things): known keys only; `rom` in the table; source formats for that ROM; paths and names by the same rules as
resources (`[A-Za-z0-9_./-]`, no `..`); offsets inside the ROM size; frame/anim/step references resolvable at run
time (a missing frame is a RecipeError naming the sprite and frame index); ops by name and arity; numbers bounded
(moves ±1024, scale 1/8-8, 1-4096 frames, 1-256 anims); `to` folders `file:data/...` or `package:data/...`; output
names unique across sprites and pictures; carried PNGs only in the fallback. Cost limits: an image over 512 px a side after any op is refused, the ops of one run touch at most 16 M pixels, a
carried PNG is at most 1 MB and is checked as indexed 128x128 before it is decoded. Run-time checks: every part fits its
page, every page index and palette exists, the written sprite reads back, `frame_count` matches.

Limits by design: no code runs from a mod (no traces, no scripts); every output is a new file (`file:` never names
a game file that exists; replacing game art stays the overlay/opd-append's job).

## 4. Our mods as data (golden: same bytes)

The canned recipes in `tools/hodlib/rom_art/` are those params, used by the old kinds' thin wrappers
(`ooe-refectio-art`, `ooe-arma-custos-art`, `cotm-worm-art` keep their names, params and outputs for one release
and run `rom-sprite` with the canned params). `test_romart.py` checks with the player's ROMs (read only, from the
zips in the checkout's root as the other tests) that the generic run gives today's converters' bytes.

**Refectio** (`refectio.json`): source `ooe-sprite` rbc05; `pack.pages` = the texture and its mirror; frames: anim
0 steps 0-5 `only: unflipped, dy: 30` (ring A), anim 0 steps 1-5 `only: flipped, dy: 30` and one `empty` (ring B,
a pose later), anim 1 steps 0-7 (plume), frames 14-19 (flecks: the frames after the plume's), 80 `band_of` frames
(12+k, band b of 10); palette index 1; `settings` = the refectio feature's layout. Fallback: Dana's generated art
as carried `png-pages` + 26 `raw` frames + the same 80 bands (`refectio_fallback.json` and the PNGs; the wrapper
keeps calling the old generator, the test checks the carried form is the same bytes).

**Arma Custos** (`arma_custos.json`): `pack: rows`; frames 0-5 twice, `flips: false, trim: true` (Dana's reader
reads the parts' flip from an unused byte, so it never flips: kept for identical bytes), ops `move 0 -cy` (cy, the
ring centre, computed once from frames 2 and 3: a number in the data) then `tilt +75 0.5` (ring A) or `tilt -75
0.5` (ring B); frames 6-8 `trim: true, palette: 1`; palettes 0 and 1 `clear0`. Fallback `{}`.

**Poison Worm** (`cotm_worm.json`): source `cotm-enemy` 50 and a `cotm-sheet` (CotM's explosion); template DLC 04's
Bat (`dlc:04/data/enemy/DLL_FCbat/...`); three sprites (body `p_PWorm.opd`, shot `p_PWormw.opd` with the explosion
frames on palette 1 and 128 animations, soul `p_PWorms.opd` with its own copies of page and palette), `boxes`
inset (2, 1) min 2, moves of 8 / 16 px on the small-worm frames, the module's animations as `anims`; the
Compendium picture as `pictures` (`DLL_PWorm.png`, 384x272 at 3x). The wrapper maps the outputs to the kit and
package exactly as today.

**Cerberus, Skeleton Bomber**: expressible in part, not converted (no golden yet). The Bomber's body and bomb are
`cotm-enemy` frames packed in rows with Legion's template, but its explosion boxes come from per-part blast tables
and its frames are cut to 32 px blocks across several pages (`cotm_bomber_art._pack`): needs a `pack: blocks`
mode. Cerberus composes heads on bodies at a per-frame anchor table and rotates the head through 31 beam angles,
builds beams from ROM tile maps and scales an orb six ways: `rotate`/`scale` ops cover the pixels, but the anchor
table, the beam tile maps and its block-derived hitboxes would need three more frame kinds. Planned when a third
mod needs them; until then those two kinds stay as they are.

**Nathan (body, DSS art)**: not expressible, by design. His DSS art is what the CotM spell code draws: the
converter runs the ROM's ARM code (`cotm_trace`) to record each card combination's draws, then lays them out; the
frame numbers go into the proxy's `nathan-dss.dat`. A data recipe can't run ROM code (section 3). His body sprite
alone (`cotm_nathan.body_sprite`) maps CotM frames onto Simon's DLC sprite by Simon's animation slots and
retargets weapon parts: possible with `rows` + `anims` and a `cotm-player` source format later.

**CotM voice banks, Nathan's banks**: now `rom-sound` data (section 7): `nathan_bank.json` and `cotm_voices.json`,
golden byte for byte (`test_romsound.py`); `cotm-nathan-bank` and `cotm-voice-banks` are thin wrappers for one
release (the voice banks stay kit outputs through the wrapper's names).

## 5. The loader side (unchanged for the player)

The player still picks their ROM in the mod's settings (the gear); the resources block takes the files; the
recipe's capability and the block's source accept the game code. `resrecipes.rom_of(kind, p)` gives a kind's
`{kind, game_code, inputs, fallback}` from its params (the static `KINDS[kind]["rom"]` for the old kinds), and
`hodmod` asks it instead of the table. The run is cached by the same key (params are part of it, and the canned
recipe files are in `CODE_FILES`).

## 6. Not in this step

`pack: blocks`; a `cotm-player` source; other ROM releases; switching cotm-enemies' kit flow
(`cotmkit` runs the old kind names: the wrappers keep it identical); Nathan.

## 7. `rom-sound`: XACT banks from ROM sounds (2026-12-01)

The user: "Not just sprites, consider sounds too". Code `tools/hodlib/romsound.py`, tests `test_romsound.py`.

```json
{"kind": "rom-sound", "output": "VX_ENEMY_X.xwb", "params": {
  "rom": "YR9E", "rate": 22050, "channels": 1, "trim": true, "fade": true,
  "sounds": {"roar": {"format": "sdat-strm", "sdat": "data/sound_data.sdat", "strm": "STRM_EN_WWOLF_OUTV"},
             "hit": {"format": "sdat-wave", "sdat": "data/sound_data.sdat", "swar": "WAVE_SE_00", "wave": 3,
                     "seconds": 2}},
  "banks": [{"name": "VX_ENEMY_X", "twin": {"name": "VXJ_ENEMY_X", "cues": "vxj"}, "to": "package:data/sound/",
             "category": 7, "volume": 110, "peak": 29000,
             "cues": [{"name": "VX_X_ROAR", "sound": "roar", "cut": 3.0}, {"name": "VX_X_HIT", "sound": "hit",
                       "gain_db": -3, "category": 9}]}]}}
```

| source | ROM | keys | decoded as |
| --- | --- | --- | --- |
| `m4a-song` | AAME | `song` (m4a song number), `seconds` | gba_m4a's render (44.1 kHz stereo), box-averaged to `rate` 44100 / 22050 / 11025 |
| `sdat-strm` | YR9E | `sdat` (ROM path), `strm` (symbol name: OoE's voices are `STRM_SHA_*`, enemy voices `STRM_EN_*`), `seconds` | the stream (PCM8 / PCM16 / IMA-ADPCM, mono or stereo), resampled linearly to `rate` |
| `sdat-wave` | YR9E | `sdat`, `swar` (wave archive symbol), `wave` (index), `seconds` | one SWAV (its loop region played once), resampled |
| `pc98-voice` | PC98-RUSTY | `ppl` (`VOICES.PPL`), `ppt` (`VOICES.PPT`), `index` (a voice, 0-71 in Rusty), `seconds` | 4-bit linear PCM, high nibble first, 16 kHz mono (`pc98.pcm4`): the PPT row's bytes of the unpacked PPL; resampled |
| `pc98-pps` | PC98-RUSTY | `pps` (a `.PPS`), `index` (slot 0-13), `seconds` | the same 4-bit PCM, one PPS slot (its tone byte, PMD's drum pitch, not applied); resampled |
| `sotn-sound` | SLUS_00067 | `id` (DRA.BIN sound table id 0x600-0xFFF, a number or "0x..."), `bank` (`common`: DRA.BIN's VAB, slot 0; else a `SERVANT/<bank>.VH/.VB`, slot 2), `seconds` | `sotn_audio.build_clip`: the row (or its script) as SPU register writes, pitch from the disc's own `_spu_note2pitch`, rendered by ps1audio at 44.1 kHz stereo and trimmed 20 ms after the last audible frame; resampled |

The SotN row is a PS1 disc: its "game code" is the disc's volume id `SLUS_00067`, which the resources block's
`ps1-disc` accept names (`volume_id`); `resrecipes._code_key` and `hodmod._disc_source` compare it there. Inputs:
`SLUS_000.67`, `DRA.BIN` and the `SERVANT/` VABs the sounds name (one required `ps1-disc` source).

Steps, per sound: decode (at most `seconds`, 20 s), convert to `rate`/`channels` ((L+R)/2 for mono), `trim` (Dana's
rule: frames above 12, 4 ms before / 60 ms after, scaled to the rate), `fade` (5 ms linear). Per cue: `cut` (seconds,
then faded again), then the bank's `peak` (one gain so its loudest sample is `peak`) times the cue's `gain_db`,
rounded half to even and clipped. Banks: one wave and one simple cue per cue entry, category (bank default, per cue
override) and the XACT volume byte; the twin holds the same waves with the cue names `same` or `vxj` (VX_ -> VXJ_: the
game swaps a cue's VX_ for VXJ_ when Japanese voices are on). `to`: `file:data/sound/` (new game files; an overlay
claims each) or `package:data/sound/`.

Writer: the shared one (`cotm_nathan_audio.wavebank` + `cotm_enemy_audio.soundbank` / `verify`), which the Enemy
Maker's own sounds (`enemysounds.build_bank`) use too; `romsound.write_bank` wraps the three. A bank with `"layout":
"cvhd"` goes through `sotn_audio.pack_banks` instead (`romsound.write_cvhd_bank`: CVHDmods' layout, one complex cue
per wave with instance limit 1, the game's distance RPC on each sound, 16 hash buckets, the wave bank unpadded after
its last wave), and its cues may carry their own `volume`. Both writers already existed; there is no third.

SotN banks as data (A7, 2026-12-01): `rom_art/shield_rod_bank.json` (15 common sounds, SE_SR_xxxx, category 9,
volume 68) and `familiar_bank.json` (17 sounds, SE_FM_xxxx; servant voices category 30 volume 90, the ghost ring 56),
both `rate` 44100, `channels` 2, `trim`/`fade` false (build_clip has trimmed), layout cvhd: golden byte for byte against
`sotn_audio.shield_rod_bank` / `familiar_bank` (`test_romsound.py`). `sotn-shield-rod-bank` and `sotn-familiar-bank`
are thin wrappers over them for one release.

Limits: 64 sounds, 600 s decoded in all, 8 banks, 256 cues a bank, a bank's .xwb 4 MiB (the game's whole sound heap is
16 MiB; the Mod Loader's sound memory estimate counts installed banks, "Bigger sound memory" raises the heap). Names:
cue and bank names 1-63 `[A-Za-z0-9_]`; a cue name only once across the recipe's banks (the game plays the first
match among loaded banks; a twin may repeat its own bank's). How a script plays a cue: the bank must be loaded (an
enemy module's bank name, or a behaviour script's `hod.sound_bank("data/sound/VX_ENEMY_X.xsb",
"data/sound/VX_ENEMY_X.xwb")`), then `hod.sound("VX_X_ROAR", x, y)` or the module's cue list.

Not in this step: loop points (the XWB loop fields and a looping XSB sound are an engine fact not tested in game yet;
a looping CotM sound is `cut`, as Cerberus's laser hum); SSEQ/SSAR sequences (OoE effects played on SBNK
instruments: needs an NDS sequencer); other ROM releases; a fallback (a sound recipe needs its ROM).

## 8. Audit items done here (modloader_generic_audit 2026-12-01)

- **A4** `character-menu-art` (resrecipes.py, `nathan_menu_art.build(reference_slot=, frame=)`): any character's four
  menu textures from a portrait, laid out like a reference character's (`dlc:NN` or `base`, its menu `slot`), `seat`
  required. Frame: the recorded ten-panel frame for Simon's panel (dlc:15 slot 9: Nathan's bytes, unchanged), else
  Dana's rule over the reference's panel and the base game's five (no stored positions). `nathan-menu-art` runs it
  (golden: `test_character_menu_art.py`). The Nathan .hodmod keeps `nathan-menu-art` until its next version (v5 is
  released, v6 is the host build; decision 2026-12-01, user asleep).
- **A8** the Mod Loader's "Dana's generated art for the X glyph" text (hodmods.py `GLYPH_NAMES` + `OOE_KINDS`) becomes
  data: rom-sprite's `fallback.note`, which `refectio.json` (glyphs mod) carries. The loader side (describe() reading
  `resrecipes.fallback_note` of the overlays made without the ROM) is the Mod Loader generic session's file; asked.

## 9. `rom-icon`: item icons from the SotN disc, the CotM ROM and Rusty's disk (A7, 2026-12-01; 9.1, 9.2 2026-12-04)

Code `tools/hodlib/item_icons.py` (parse, rom_spec, outputs, run), tests `test_font_icons.py`.

```json
{"kind": "rom-icon", "output": "icon00_sub.dds", "params": {
  "rom": "SLUS_00067", "sheet": "sub",
  "icons": [{"cell": 81, "relic": 18}, {"cell": 90, "icon": 120, "palette": 5}]}}
```

| key | meaning |
| --- | --- |
| `rom` | `SLUS_00067` (the SotN USA disc's volume id; the only reader so far). Reads `DRA.BIN`; capability `sotn-convert` |
| `sheet` | `item`, `sub`, `armor` or `weapon`: the base sheet `data/gimmick/icon/icon00_<sheet>.dds` (the output; the game's own file, changed) |
| `icons` | 1-8 entries, each `{cell, relic}` (the icon and palette words of relic 0-29's row of DRA.BIN's relic table, +0x8720 + 16n + 8) or `{cell, icon, palette}` (DRA.BIN's 4-bit icon table +0x25324, 0-618; palettes +0x388D4, 0-511); cells 0-127, each once |

Each icon is drawn as `item_icons.sotn_icon` (PS1 15-bit colours to the sheet's A1R5G5B5, colour 0 transparent) and
put with `put_icon`: the same sheet when the cell holds exactly that icon, refused when the cell holds anything else
(so two mods stack; the kind is in `hodmod.COMPOSING_KINDS`). Another disc's icon tables would be another `rom` row.

The audit's suggestion was "item-icon-art taking a recipe output as its drawing". Decision (Opus, 2026-12-01): a
generic kind that reads the disc itself. item-icon-art is a game-only kind (no dump), and changing whether a kind reads
a dump by its params would touch every `is_game` caller. A recipe output feeding another recipe is a loader feature
nobody has built. rom-icon is the same shape as rom-sprite and rom-sound.

Golden: `rom_art/sotn_card_icon.json` (relic 18 into cell 81 of sub) gives `item_icons.with_card_icon`'s bytes, on a
synthetic sheet and disc and on the real ones. `sotn-card-icon` is a thin wrapper over it for one release.
`with_card_icon` also checked that relics 18-22 share one icon (a USA-disc check); the generic run relies on the
resources block's sha256 pins instead.


### 9.1 Circle of the Moon and Rusty (PC-98) (2026-12-04, asked by Dana)

`rom` `AAME` (CotM USA ROM, `gba-rom`, capability `cotm-convert`, reads the whole ROM as `rom-sprite` does and is
held to the same SHA-1 by `cotm_gfx.check_rom`) and `PC98-RUSTY` (`pc98-hdi`, `pc98-convert`, reads the files its
icons name). Code `item_icons._icon_cotm`, `cotm_icon`, `_icon_pc98`, `pc98_icon`; tests `test_rom_icons.py`.

| `rom` | icon keys | drawn as |
| --- | --- | --- |
| `AAME` | `cell`, `parts`, `tiles`, `tiles_size`, `palette`, optional `tile_base` (default 0), `lz77` (default false) | the part records from `parts` to the first with flag bit 0 (at most 16), each baked with its flips (`cotm_gfx.baked`) from the tiles (raw `tiles_size` bytes, or BIOS LZ77) loaded at VRAM tile `tile_base`, in the palette at `palette`; at most 16x16, centred |
| `PC98-RUSTY` | `cell`, `tbl`, `rgb`, `frame`, optional `dat`, `crop` `[x0, x1]`, `size` `[w, h]` | `pc98.Sheet` frame `frame` (unmasked pixels clear) in the `.RGB`'s colours (`c * 17`), columns `x0`-`x1` kept, then nearest-neighbour to `w` x `h` as Pillow's `Image.NEAREST` (`item_icons._taps`: the step added in doubles, so 16 to 15 rows takes row 7, not 8); at most 16x16, centred |

Dana's two icons as data (her `mods/nathan/tools/nathan_card_icons.py` `drop_sprite` and
`mods/rusty/tools/rusty_subweapons.py` `icon_images`, read for the addresses and the method, not run):

```json
{"kind": "rom-icon", "output": "icon00_sub.dds", "params": {"rom": "AAME", "sheet": "sub", "icons": [
  {"cell": 80, "parts": "0x454140", "tiles": "0x4548A4", "tiles_size": 7104, "tile_base": 768, "palette": "0x453EC0"}]}}
{"kind": "rom-icon", "output": "icon00_sub.dds", "params": {"rom": "PC98-RUSTY", "sheet": "sub", "icons": [
  {"cell": 48, "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "frame": 9, "crop": [6, 26], "size": [16, 15]},
  {"cell": 49, "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "frame": 8, "crop": [6, 26], "size": [16, 15]},
  {"cell": 50, "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "frame": 6, "crop": [6, 26], "size": [16, 15]},
  {"cell": 51, "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "frame": 7, "crop": [6, 26], "size": [16, 15]}]}}
```

Checked on this PC's images (2026-12-04): the CotM ROM (SHA-1 d661b01e..., the one `cotm_gfx` pins) holds the card's
two 8x16 part records at 0x454140/0x454148 (the second ends the frame), the sheet the game DMAs from 0x084548A4 to
object VRAM 0x06016000 (tile 768, 0x1BC0 bytes; the copies at ROM 0xD1CC and 0x62928) and palette 0x08453EC0 loaded
to object palette 1 (0x62940). Nathan's card and Rusty's four pickups (the English-patch disk, 46 OkuMen v1.0.3) come
out with the same visible pixels as Dana's steps; empty cells differ only in the colour bits behind alpha 0, which
`put_icon` clears as it always has. Cells 48-51 and 80 are free in the base sub sheet. Not tried: the Japanese Rusty
disk, and the icons in the game.

### 9.2 More than one icon recipe on a sheet (2026-12-04)

`item-icon-art` takes up to 8 drawings (`item_icon.png` + `cell`, `item_icon2.png` + `cell2` ... `item_icon8.png` +
`cell8`, in order, every cell different). One mod may also have several overlays of `hodmod.CHAINING_KINDS`
(`item-icon-art`, `rom-icon`, `sotn-card-icon`) on one sheet: the loader runs each later one on the sheet as the one
before it left it (`_resource_run`'s `base`), instead of refusing "made twice by this mod". Its `expect_sha256` is
that sheet's. A chain stops at any other overlay of the file, and every other resource recipe still makes a file only
once per mod.

## 10. What stays a named SotN kind (A7 decisions, 2026-12-01)

- **`sotn-familiar-art`, `sotn-shield-spells`**: they trace the disc's own code (sotn_trace) to lay the art out. A data
  recipe can't run disc code (section 3), and K7 retires both kinds (audit C3). They are not generalised. The Lua
  Familiars still need their frame map, so `sotn-familiar-art` takes `{"behaviour": true}`. That run makes the same
  sprites and `art.json` (`sotn_familiars.art_json` of the run's own familiars.dat, checked against its P_ARU_00.OPD as
  before) instead of familiars.dat. `resrecipes.output` gives `("data", "art.json")`, a behaviour data file
  (`hodmod.BEHAVIOUR_OUTPUTS`, the Mod Loader's side of audit C3). A behaviour block names it as `"data": {"art":
  {"build": {"kind": "sotn-familiar-art", "params": {"behaviour": true}, "output": "art.json"}, "sha256": ...}}`, so no
  .hodmod carries art made from the builder's disc. The `{}` run is unchanged (the shipped Familiars v6 claims all of
  its outputs). Golden: the same sprites and `art_json(familiars.dat)` on the real disc (`test_familiars_mod.py`).
  `make_hodmods.py --familiars-lua` builds the Lua Familiars that way (`FAMILIARS_ART_BUILD`): its sotn-familiar-art
  overlays come from the `{"behaviour": true}` run and its `data.art` names that run's art.json by recipe, so the .hodmod
  carries only main.lua, settings.json and Dana's card drawing. The art.json is byte for byte the file the build carried
  before (golden on the real disc).
- **`sotn-rod-sprite`** becomes data: `rom-weapon` (section 11) with `rom_art/shield_rod_sprite.json`.

## 11. `rom-weapon`: a SotN weapon slot as a HoD weapon sprite (A7, 2026-12-01)

Code `tools/hodlib/romweapon.py`, tests `test_romweapon.py`.

```json
{"kind": "rom-weapon", "output": "P_ARSW1B.OPD", "params": {
  "rom": "SLUS_00067", "slot": 7, "animations": "0x8017AC28", "count": 1,
  "template": "opd/weapon/ar/P_ARSW04.OPD", "palette": "C_ARSW03.COL", "page_header": "opd/weapon/ar/T_ARSW03.CSR",
  "sprite_id": 27, "package": 2}}
```

| key | meaning |
| --- | --- |
| `slot` | BIN/WEAPON0.BIN slot 0-63 (0x7000 bytes each: 0x4000 of 4-bit graphics, then the overlay code loaded at 0x8017A000) |
| `animations`, `count` | the slot's WeaponAnimation records (16 bytes each, an address in the overlay's code) and how many (1-8): each record's palette offset, seven pose lists and hitbox table |
| `template` | a game sprite (`opd/...` under data/ or `dlc:NN/data/...`) whose frame head, animation heads and step tails the output takes (HoD's own club sprites are the model: the Mace for the rod) |
| `palette` | optional: the palette name the template must name (the output draws with it: no .col is written) |
| `page_header` | a game .csr whose 0x230-byte header the pages take |
| `sprite_id`, `package` | names P_ARSW<id>.OPD, T_ARSW<id>.CSR (T_ARSW<id>B.CSR when the parts use the sheet's right half); in `dlc:NN/data/opd/weapon/ar/` (the package whose weapon table holds the weapon's row: the game looks a DLC weapon's sprite up there) or, without `package`, the base `data/opd/weapon/ar/`. All new files |

The conversion is `sotn_sprites.convert_weapon`, the rules HoD used for its own SotN clubs (Dana's shield_rod.py): SotN
frame n -> HoD frame n - 1, parts moved by (32, 31) in reverse order, clut + the slot's palette offset, flag bit 1 ->
flip, hitbox (cx, cy, w, h) -> (cx + 32 - w, cy + 31 - h, 2w, 2h), pose list i + 1 -> animation i. `validate_clubs`
rebuilds HoD's Mace, Holy Rod and Moon Rod from their slots by the same rules. WEAPON0.BIN is checked against the USA
release's SHA-1 (`sotn_sprites.check_disc`).

Why not a `rom-sprite` source format: rom-sprite writes its own palette and pages with a fixed folder rule
(`file:data/opd|enemy/...`), takes frames one by one and builds animations from a step list. A SotN weapon keeps the
template's palette, goes into an official DLC's folder, and takes all its frames, hitboxes and animations from the
slot's pose lists. As a rom-sprite mode it would have been a second writer inside rom-sprite, so it is its own small
kind.

Golden: `shield_rod_sprite.json` plus the old kind's `sprite_id`/`package` gives `sotn_sprites.rod_sprite`'s bytes
(`test_romweapon.py`, real disc and dev game). `sotn-rod-sprite` is a thin wrapper for one release: its params stay
`{sprite_id, package}` and the rest comes from the canned file (`resrecipes.CANNED_WEAPON`).

## 12. `ds-sprite`: Dawn of Sorrow and Portrait of Ruin (2026-12-04)

A tester asked for Dawn of Sorrow art (the Hippogryph soul's high jump; "Gryphon" in the request). DoS (`ACVE`) and
PoR (`ACBE`), USA releases, join `YR9E` as `nds-rom` games: `rom-sprite` source format `ds-sprite`, `rom-sound`'s
`sdat-strm` / `sdat-wave`, capabilities `dos-convert` / `por-convert` (one per game, as the loader names the player's
ROM per game). `ds-sprite` also works on `YR9E`; `ooe-sprite` stays as it is. `rom-icon` was not extended: the DS
item icons are a separate one-dimensional tile layout with per-game icon tables, not cheap.

**The engine (DSVEdit's format notes as hints, checked on OoE's ROM):** all three games share the sprite structures.
A frame is 12 bytes (u16 ?, u8 hitboxes, u8 parts, u32 first hitbox, u32 first part), a part 16 (s16 x, y, u16 u, v,
w, h, u8 page, u8 flip: bit 1 x, bit 0 y, u8 palette, u8 ?), an animation 8 (u32 steps, u32 first step), a step 8
(u16 frame, u16 ticks, u32 ?). A sprite is either an `so/` file (u32 `0xBEEFF00D`, then u32 offsets: parts, hitboxes,
frames, frame delays, animations, two unused, the footer, then u32 frames, u32 animations; offsets in frames and
animations count from their lists) or kept in the game's code at a RAM address (u16 frames, u16 animations, u32 frame
list, u32 animation list; every pointer a RAM address). Pages are plain files (`sc/`, `sc2/`), 4-bit, low nibble
first: 128x128 (0x2000 bytes) or 256x256 (0x8000, which takes four page numbers, as the game counts them); 0x4000 and
0x10000 are 8-bit (256-colour) pages, refused. A palette list is u8 0, u8 ?, u8 rows, u8 0, then rows x 16 BGR555
colours. The arm9 and the overlays are not compressed (no OoE overlay has the compressed flag; one that has it is
refused).

**Source:** `{"format": "ds-sprite", "sprite": "so/p_x.dat" | {"ram": A} | {"ptr": A}, "pages": [up to 64 files, in
the sprite's page order], "palettes": {"ram": A} | {"ptr": A} | {"at", "size", "skip"}, "code": ["arm9", <overlay
numbers>]}`. `ptr` reads a u32 at A (a game table's field, as DSVEdit's player list: GFX list +0, sprite +4, palette
+8). `code` is needed exactly when something is given by RAM; each listed block is placed at its RAM address (the
header's arm9 address at 0x28, the overlay table's), and two that share RAM are refused. Frames take `frame` or
`anim` + `step`; pack rows only (pack pages stays `ooe-sprite`'s). A part's own palette byte is not followed: the
sprite's `palettes` entry (`{"src", "index"}`) picks one palette for the frame.

**Inputs:** the `so/` file and pages by path; a palette range by `{offset, size}`; for `code`, the header range
(`{offset 0, size 512}`) with `ftc/arm9.bin`, and `ftc/arm9_overlay_table.bin` with `ftc/overlay9_<n>` per overlay.
These `ftc/` names (DSVEdit's) are files `hodlib/dumps.NdsRom` serves from the header, the overlay table and the
FAT; a real file of the same name wins.

**`tools/ds_sprite_info.py` (the author's side):** reads the author's own ROM; `--player <name>` follows the player
table (DSVEdit's USA addresses) to the sprite, the GFX list's pages (wrapper -> asset list -> file) and the palette
list, finds which code holds each address (the arm9 and the overlays the game keeps loaded), prints the source and the
resources files with sha256, lists an animation (`--anim`), draws its frames (`--png`) and writes a hodmod fragment
(`--recipe`, `--name` up to 5 characters: `c_<name>.col` must fit the template's 11-character palette slot). PoR and
OoE players name their files by asset index (+0x12 sprite) when the sprite pointer is a buffer filled at run time. On
DoS, a sprite pointer that is neither an asset nor in the code stops with the entry's file-name field shown: name the
sprite with `--sprite`.

**Checked** (`tools/hodlib/test_ds_sprite.py`): synthetic (file, RAM and pointer sprites give the same frames; 128
and 256 pages; refusals) and on OoE's ROM: `so/p_rbc05`/`p_rbc09` read as `ooe-sprite` does, `arma_custos.json` with a
`ds-sprite` source makes the same files byte for byte, every `so/` file parses, the common sprite in the arm9 (RAM)
draws its candle and money bag in the right colours, and the helper's Shanoa fragment parses as a hodmod and runs.
**Not checked:** no DoS or PoR ROM was on this PC (2026-12-04). Their asset-list, overlay and player-table addresses
are DSVEdit's; whether DoS's player sprites are files or RAM, Soma's page files, the Hippogryph jump's animation
number and the DoS/PoR `.sdat` paths are unknown until someone runs the helper on those ROMs. No game check was run.
