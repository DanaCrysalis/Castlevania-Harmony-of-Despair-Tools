# Rusty (PC-98) file formats (2026-12-02)

Status: reversed from the game's own files on the user's two copies, and checked against every file of their kind.
Code: `tools/hodlib/dumps.py` (`Pc98Hdi`), `tools/hodlib/pc98.py` (the formats), the `pc98-tbl` source of rom-sprite
(`romart.py`), the `pc98-voice` / `pc98-pps` sources of rom-sound (`romsound.py`) and `tools/pc98_anim.py`; tests
`tools/hodlib/test_pc98.py`. Recipes: `ROM_ART_RECIPES.md` 2.1, 2.2 and 7; modder guide
`docs/HODMOD_REFERENCE_FOR_AI.md` 7.4/7.5. Dana's request 9 (`docs/start_here/DANA_REQUESTS_START_HERE.md`). Dana's own
extractor (`rusty_extract.py`) was not available: everything here was worked out without it.

No Rusty data is in the repo. The sha256 values below are hashes of the player's files, used to tell releases apart.

## 1. The two releases

| | Japanese (C-Lab) | English patch (46 OkuMen T-En v1.0.3) |
| --- | --- | --- |
| image | `Rusty (C-Lab).hdi`, 10,817,536 bytes, sha256 `39189ed7...0c51` | `Rusty (Japan) [T-En by 46 OkuMen v1.0.3].hdi`, 10,479,616 bytes, sha256 `a7d192b9...e2e2` |
| HDI geometry | 256-byte sectors, 33 sectors, 4 heads, 320 cylinders | the same, 310 cylinders |
| partition | `Rusty`, FAT12 (BPB "NEC 5.0") | `MS-DOS 6.20`, FAT12 (BPB "NEC 6.2") |
| game folder | `RUSTY\` | the root |
| `JO.EXE` (the game) | `25c21c494bb8b7eb1f6664ba13d34ea4042a6ee3a9596169b72e6df3d9b6b111` | `94a543108e0770ad92ead333334672bdfe851569d5fcac4119db123ac8596804` |

Both images hold the same 414 game files. The patch changes the story and text programs (`STORY*.COM`, `ENEMY4/9/10.COM`,
`VISUAL.COM`, `OP.COM`, `JO.EXE`, `GRPEGC.COM`, `BOOT.COM`), some pictures (`GIRL2A/5A/7A.MAG`, `R_A23/31/36.MGX`,
`STAFF*.MGX`); its MS-DOS files sit in the game's folder (the root), the Japanese disk's at the root beside
`RUSTY\`. Every sprite sheet (`*.TBL`, `*.DAT`), palette (`*.RGB`) and sound (`VOICES.*`, `*.PPS`)
is byte for byte the same in both, so one recipe with one set of sha256 pins works on either release; only where the
files are differs. A resources block tells the releases apart by `JO.EXE`'s sha256 and names each release's folder
(section 7).

## 2. The disk: HDI and FAT

**HDI header** (Anex86, little-endian u32s): `+0x00` 0, `+0x04` disk type, `+0x08` header size (4096 here), `+0x0C`
data size, `+0x10` sector size, `+0x14` sectors per track, `+0x18` heads, `+0x1C` cylinders. The data size is
sector size x sectors x heads x cylinders (checked). The disk follows the header. T98-Next's `.nhd` is read too
(`"T98HDDIMAGE.R0\0"`, then at `+0x110` u32 header size, u32 cylinders, u16 heads, u16 sectors, u16 sector size,
as Neko Project II reads it); only a synthetic one was tested, no real file.

**PC-98 partition table:** disk sector 1 (byte 256 of the disk here), 32-byte entries: `+0` mid (0xA1: bootable,
MS-DOS), `+1` sid (0x81: active FAT12/16), `+4..7` IPL sector, head, u16 cylinder, `+8..11` start sector, head, u16
cylinder, `+12..15` end, `+16` a 16-byte name. Start LBA = (cylinder x heads + head) x sectors + sector: both disks
start at cylinder 1 = LBA 132 = byte 33,792 of the disk. The reader takes the first entry whose sid (low 7 bits) is a
FAT id (0x01, 0x11, 0x21, 0x31, 0x44) and whose first sector is a FAT boot sector.

**FAT** (both disks): 1024-byte logical sectors (PC-98 MS-DOS), 4 sectors a cluster, 1 reserved sector, 2 FATs of 4
sectors, 768 root entries, 9900 sectors, media 0xF8: 2466 clusters, so FAT12 (FAT16 from 4085 clusters on).
Directory entries are the usual 32 bytes (8.3 names in Shift-JIS, attribute, cluster at `+26`, size at `+28`);
deleted (0xE5), volume label and long-name entries are skipped.

## 3. Packed files ("LZ")

Most game files start `"LZ\x1a"` + u32 unpacked size, then an LZSS stream (Okumura's LZSS): a 4096-byte ring, zero
filled, first written at 0xFEE; a flag byte gives the next 8 items, low bit first, 1 = a literal byte, 0 = a 2-byte
reference: position = byte0 | (byte1 & 0xF0) << 4, length = (byte1 & 0x0F) + 3. Checked: every `.TBL`, `.DAT`, `.MAP`,
`.ANI`, `.PPS` and `VOICES.PPL` unpacks to exactly its stated size, using exactly every byte of the stream. `.RGB`,
`VOICES.PPT` and the programs are stored as they are. `pc98.unpack` reads both.

## 4. Sprite sheets: `.TBL` + `.DAT`

**`.TBL`** (unpacked): u16 frame count, 6 zero bytes, then 12 bytes a frame:

| at | field |
| --- | --- |
| +0 | u16 paragraph |
| +2 | u16 offset: the frame's pixels start at paragraph x 16 + offset in the unpacked `.DAT` (a far pointer, segment first) |
| +4 | u16 width in pixels (a multiple of 8) |
| +6 | u16 height |
| +8 | u16 x, +10 u16 y: where the frame sat on the artist's sheet (frames of one sheet in rows of 48 or 64 pixels). Not a draw offset: it is not used by the reader |

The offsets sometimes reset (paragraph 2048 with a byte offset of 10,662, later 4096 with 33,444 read as unsigned):
the address is always paragraph x 16 + offset, and the frames follow each other with no gaps.

**`.DAT`** (unpacked): each frame is five planes one after another, each `height` rows of `width / 8` bytes, the
leftmost pixel in bit 7: first the **mask** (1 = the sprite's pixel, 0 = transparent), then **planes 0, 1, 2, 3**,
which give the colour's bits 0-3 (colour = p0 | p1 << 1 | p2 << 2 | p3 << 3). Pixels outside the mask are colour 0 in
every file. Colour 0 inside the mask is opaque black: Rusty's outlines are drawn with it (PAGE0 has 6,982 such pixels),
so the reader keeps "transparent" and "colour 0" apart.

Checked: all 66 sheets (2,244 frames) on the disk: every frame fits its `.DAT`, the last frame ends exactly at the
`.DAT`'s end, every `.TBL` is 8 + 12 x count bytes and its header bytes are zero. The row-interleaved layout (mask,
p0, p1, p2, p3 per row) gives noise; the plane-after-plane layout gives clean art (renders in `work/pc98_rusty/png/`).
Frames are 8 to 528 pixels wide and up to 97 tall.

**Rusty's sheets** (the game loads `page0` to `page2` and `cursol` itself, `JO.EXE`'s file list):

| sheet | frames | what |
| --- | --- | --- |
| `PAGE0` | 88 | Rusty facing left: 0-33 standing, walking, jumping, crouching, attacking, hurt, down; 34-38 five larger poses (36-38 the rope swing). **39-72 are 0-33 mirrored left to right** (facing right) and 73-77 are 34-38 mirrored; 78-87 are ten more poses facing right, which the game only draws as frame 39-48 + 39: 78-81 the upward whip, 82-87 hurt. The PC-98 has no hardware flip, so the game stores both facings (test_pc98 checks the mirror pixel for pixel). |
| `PAGE1` | 29 | her whip, 8 to 128 pixels wide: 0-5 facing right, 6-11 facing left, 12-16 whipping up; 17-28 a bird and its flight |
| `PAGE2` | 83 | items, hearts, 1UP, the status bar parts, flames and bursts, sub-weapon art (a four-point star, blades) |
| `CURSOL` | 4 | the menu cursor |
| `KIME` | 17 | more poses of Rusty, 64x48 cells (a "kime" pose set) |
| `PAGE3_<n>L/M/R`, `BOSS*`, `LASTBOSS`, `CLEAR*`, `BG5_*SPR` | | each stage's enemies (an `L` sheet's frames are its `R` sheet's mirrored: all 34 of `PAGE3_1`), bosses, stage-clear pictures |

**Draw offsets:** the `.TBL` has no hot spot; the game keeps Rusty's and her whip's in `JO.EXE` (read 2026-12-02,
both releases alike) and draws everything else by the frame's bottom centre. `JO.EXE` is packed with Microsoft **EXEPACK** (`"RB"` at the entry `CS:0x10`; run-length commands `0xB0` fill
and `0xB2` copy, read from the end, bit 0 = last; `pc98.unexepack`), which is why its code looked garbled before. Once
unpacked, the draw (image `0x22BF`, data segment `0x6E7`) takes her frame `[0x25F0]` (0-48) and adds the table at
**`DS:0x263E`, 4 bytes a frame (s16 x, s16 y)** to her position: where the frame's top-left goes in her **64x48**
player box. The graphics driver (`GRPEGC.COM` / `GRPGDC.COM`, LZ-packed, called through `JO.EXE` `0xE6C` with the
function in `ax`, `bx` = effect << 12 | slot << 8 | frame) has two draws: **function 4** puts the frame's top-left at
column `cx` (in **8-pixel bytes**, 80 a line) and row `dx`; **function 5** puts its bottom centre there (`dx -= h - 1`,
`cx -= w >> 4` bytes). Rusty is drawn with function 4, so her table's x counts bytes: **x x 8 pixels**. Facing right
(`[0x29EF]` = 1; -1 is left) it draws frame + 39 (`add bl, 0x27`) at the same place, as it does for her upward whip
(39-42) and hurt (43-48) poses in any facing: those are PAGE0's 78-87, placed by table entries 39-48. Frames 36-38
(the rope swing) get an extra x from `DS:0x290F` (s8 at even offsets, in bytes: facing left +3, +1, -5; right -3, +1,
+3). Every other frame is **centred at x = 32** (x x 8 + width / 2); 33 of the 39 frames stand on the box's bottom row
(y + height = 48), 12, 16, 18 and 38 end a row higher, 36 and 37 hang 5 and 17 below. `pc98.rusty_offsets` finds both
tables through the code that reads them (`mov bp, table; xor ah, ah; mov al, bl; shl ax, 2; add bp, ax`, and `mov
si, table; ...; sub ax, 0x24`), not by fixed addresses.

**The whip** (PAGE1, function 4 too, `0x24FB`): three tables of 6-byte entries (s16 x in bytes, s16 y, u16 frame), 5
a facing (left, then right at +0x1E), one entry an attack phase (`[0x25FB]` 1-5, later phases repeat 5): `DS:0x277A`
whipping up (`[0x25FC]` = 1, frame + 12), `DS:0x2702` standing, `DS:0x273E` crouching (`[0x29F4]`); facing left the
frame gets + 6. x and y place the frame's top-left in her box, so the whip lines up with her frames
(`pc98.whip_offsets`; `whip_anchors` gives each frame its standing place, crouching ones sit 10-12 rows lower).

**Every other sheet** (items, enemies, bosses, the stage-clear pose) is drawn with function 5 at the object's place:
the frame's top-left goes 8 x (width >> 4) pixels left of it (whole bytes: a 40-wide frame sits 16 in, not 20) and
height - 1 rows up, its last row on the point (`pc98.draw_anchor` puts the recipe origin one row lower, as for Rusty, whose last row is her box's row 47 with the origin at 48). Enemy parts add their own offsets (the stage scripts below).

The recipe source's `origin`: **`"game"`** places every frame as the game does. On PAGE0 and PAGE1 it takes
`"exe": "JO.EXE"` (and only there) and uses the tables above with the origin at the box's bottom centre (32, 48):
frame f's top-left is at (x - 32, y - 48), so her frames and the whip line up; PAGE1's frames 17-28 (the bird) are
drawn bottom-centre. Any other sheet needs no `JO.EXE`: the origin is the game's draw point (x = -8 x (w >> 4),
y = -h: the last row just above it, as Rusty stands on her box's bottom row). Otherwise each frame's origin is its
bottom centre (x = -w/2, y = -h; the default), `center` or `top-left`. A frame's `["move", dx, dy]` op adjusts one
frame. Scaling (below) moves the origin with the pixels.

**Pixel aspect and `scale`:** the PC-98's 640x400 screen is shown on a 4:3 monitor, so its pixels are 1.2 times
taller than wide and raw frames look squashed in HoD, whose pixels are square (Dana's `rusty_extract.py` corrects
this the same way). The source's `scale` picks how frames are scaled; scaling is nearest neighbour only, so every
pixel stays one of the sheet's colours (`pc98.resize`). Rows are counted from the feet and columns from the centre, so
every frame repeats or drops the same body lines and an animation doesn't shimmer. The columns are mirror-symmetric
and the width keeps the frame's parity, so a frame stored mirrored (PAGE0's 39-72) scales to the exact mirror of its
partner. The origin is worked out on the scaled frame.

| `scale` | what it does |
| --- | --- |
| absent, `"aspect"` or `{"mode": "aspect"}` | **the default:** corrects the aspect only. `keep`: `height` (default: width x 1/1.2, PAGE0's frame 0 goes from 48x45 to 40x45) or `width` (height x 1.2) |
| `"none"` | the raw PC-98 pixels |
| `"alucard"`, `"shanoa"`, `"richter"`, `"yoko"` or `{"mode": "match", "match": ...}` | stands a pose as tall as that HoD character (48, 46, 44, 44 pixels, Dana's measurements of their standing frames) or `match` pixels (8-256), the width scaled 1/`pixel_aspect` of that. `frame` (default 0) is the pose whose drawn rows are measured |
| `{"mode": "factor", "x": ..., "y": ...}` | free factors, 0.25 to 4 each (no aspect correction added) |

`aspect` and `match` also take `pixel_aspect` (0.5 to 2, default 1.2) and `slim` (0.5 to 1.5, default 1: an extra
width factor, an art choice such as Dana's 0.85). Every frame is at most 512 pixels a side after scaling.

**Animations** (read 2026-12-02, both releases alike). **`python tools/pc98_anim.py JO.EXE`** prints Rusty's tables,
**`python tools/pc98_anim.py ENEMY1.COM`** a stage's scripts (either can be read from the disk image:
`python tools/pc98_anim.py DISK.hdi ENEMY1.COM`; `--json` for JSON). A tick is one pass of the game's main loop (its
rate was not measured).

*Rusty's* frame is chosen by code each tick (`JO.EXE 0x27C5`), not by a table. Frames are PAGE0's facing left; facing
right adds 39 (78-87 are drawn only that way):

| motion | frames |
| --- | --- |
| standing | 0 |
| walking | 0-7, one a tick, looping |
| jumping | 8, 9 (by `[0x2A11]`'s sign), 10 at the top of the jump (`[0x2A0F]` = 0x7FF1 or 0x800F) |
| crouching | 11 |
| whip on the ground / in the air / crouching | 25-27 / 28-30 / 20-22, one each for attack phases 1, 2, 3 and after (the air one on the ground too while `[0x2600]` is not 0xFF) |
| whip up | 39-42 for phases 1-4 and after, drawn as 78-81 |
| hurt | the table at `DS:0x27B6` (43-48) by the hurt timer `[0x2600]` / 2, drawn as 82-87 |
| rope swing | 36, 37 or 38 by the swing angle `[0x2A37]` (below 0x70, up to 0x90, above; facing right the other way round) |
| state `[0x25F8]` (not named) | 23, or 24 while `[0x25F9]` is set |
| state at `0x28D7` (not named) | 31 + `[0x2607]` / 4: a new frame every 4 ticks |
| special move `[0x25FD]` | 8 steps by `[0x25FE]` / 2 from `DS:0x27BC` (facing right) / `DS:0x27EC` (left), 6 bytes each (u16 frame, s16 x in bytes times the facing, s16 y): frames 2, 35, 0, 1, 6, 34, 4, 5, drawn at frame 34's place plus that |
| stage clear | KIME (loaded into slot 0) frames 0-16 from `DS:0x281C` by `[0x2A2B]`, one a tick, holding 16. While `[0x2A2A]` is set she is drawn from slot 0 with function 5 at her box + (32, 47), no table, no +39 |

Frame 0xFF (set while she blinks after a hit) draws nothing. `pc98.rusty_tables` reads the hurt and special-move
tables; the whip's are above.

*Stage programs* (`ENEMY<n>.COM`, LZ-packed, loaded at segment `0x6A5A`): the first word points to a list of a
pointer a type (`[object + 0xE]`). A type's pointer is a script, or a list of a pointer an action (the object's action
byte `[+0x1A]`, 0xFF = none). A script is 4-byte entries, one a tick (step `[+0xC]`, hold counter `[+0xD]`):

| entry | meaning |
| --- | --- |
| u16 0, u8 slot, u8 frame | one sprite at the object's place |
| u16 pointer, u16 0 | parts: 4 bytes each (u8 slot, u8 frame, s8 x in bytes, s8 y), 0xFFFF ends them |
| -1 | loop to the first entry (takes no tick) |
| -2, u16 n | show the entry before n + 1 ticks more (n + 2 in all) |
| -3 | the object vanishes |
| -4 | show the entry before from now on |
| -5, u16 pointer (first entry only) | a still pose: entry v (-5 and a pointer to the entry to draw) for the object's variant `[+0xB]` |

All are drawn with function 5. An object that turns (`[+0x18]`) draws slot + 1 when its direction byte `[+0xA]` is
below 0x80 and the slot is below 5 (R -> L: the L sheet is R's frames mirrored) with the parts' x as written, and
above 0x80 slot itself with x negated (`0x4E74`, `0x4EB3`). The game slows scripts of types 0x1C and up to one step
in 4 ticks while `[0x2A33]` is set, and stops them while paused (`[0x2A82]`). `pc98.stage_animations` reads them
(every type of all ten stages: 63-89 types, 85-132 scripts, up to 100 steps).

**Sheet slots** (`DS:0x2A99` the `.TBL` far pointers, `DS:0x2AF1` the `.DAT` ones): 0 `PAGE0`, 1 `PAGE1`, 2 `PAGE2`
(`JO.EXE` loads them at start), 3 `PAGE3_<n>R`, 4 `PAGE3_<n>L`, 5 `PAGE3_<n>M` (`JO.EXE 0x6812` from the stage's
file list in `STORY<n>.COM`: bg, `ENEMY<n>.COM`, the three sheets, boss, kime, clear, music). `STORY<n>.COM` loads the
boss into 3 for the boss fight and KIME / `CLEAR<n>` into 0 at the stage clear; `CURSOL` goes into 0 on the menus.
Every frame the ten stage programs name fits its sheet (PAGE2's 83, each stage's R and M sheets, the boss's).

## 5. Palettes: `.RGB`

48 bytes, stored as they are: 16 colours of 3 bytes, **R, G, B**, each 0-15 (the PC-98's 4096-colour analog palette).
The order is clear from the colours: slots 6-10 of every stage palette are a ramp such as `4,1,0 7,3,1 9,5,3 11,7,5
12,9,7` (red over green over blue: skin), slot 11 `9,11,2` and 12 `2,7,4` her green hair, 15 `12,13,13` near-white.
In G, R, B order the skin would be green.

The PC-98 has one 16-colour palette for the whole screen, so **sprites take the stage's palette**: there is no
palette per sheet. The 14 `.RGB` files are the stages' (`BG1`, `BG2`, `BG2N`, `BG3`, `BG4`, `BG5_1`, `BG5_3`, `BG6`,
`BG7`, `BG8`, `BG8B`, `BG9`, `BG10`, `LASBOSBG`). Rusty uses colours 0, 2-12 and 15 (never 1, 13 or 14, which the
stages use for themselves); slots 2-5 (her suit's blues) and 6-10 shift a little from stage to stage (lighting), the
rest stay. `BG1.RGB` is the first stage's: a recipe chooses the stage whose look it wants.

To HoD: each 4-bit channel becomes 5 bits as `c x 2 + c >> 3` (0 -> 0, 15 -> 31). HoD draws index 0 transparent,
so opaque colour 0 is moved to a slot the sheet never draws (the source's `black`, by default the lowest free slot:
1 for PAGE0), and that slot gets colour 0's RGB.

## 6. Sounds: `VOICES.PPL` / `VOICES.PPT` and `.PPS`

The game plays digital sound through **PDR** (`PDR.COM`, "SSGPCM(x2) sound driver for PC-9801 Version 2.4", by
NaoNeko and Kaja, 1992-93): 4-bit samples played on the YM2203/YM2608 SSG channels, whose levels it combines so the
4 bits come out **linear**. PDR's "high-speed mode" is **16 kHz** (its help text; it picks the mode by itself, and
16 kHz on a fast machine is the game's intended rate). PMD and `PPSDRV.COM` drive the music and PPS drums.

**Samples:** 4 bits each, two a byte, **the high nibble first** (the high-first order moves 0.96 levels a sample on
average over the voices, the low-first 1.27: the other order is the noisier one), unsigned with silence at 7-8.
The reader makes PCM16 as (2v - 15) x 2184 (0 -> -32760, 15 -> +32760), mono, 16,000 Hz.

**`VOICES.PPT`** (288 bytes, stored): 72 entries of u16 paragraph, u16 byte length; voice k is `length` bytes from
paragraph x 16 of the unpacked **`VOICES.PPL`** (1,043,872 bytes). Each voice starts on a paragraph after the last
(lengths round up to 16); the last ends exactly at the file's end. Voice 0 is 13,793 bytes: 27,586 samples, 1.72 s.
These are the character voices (130 s in all).

**`.PPS`** (packed; the PMD PPS format): 14 entries of u16 offset, u16 length, u8 tone, u8 volume (84 bytes), then
the 4-bit data. An empty slot is all zero. `GAMES.PPS` holds 5 effects, `DRUMS.PPS` 11 drum sounds, `EC.PPS` 7,
`CLEAR.PPS` 1. The tone byte (DRUMS slot 10 = 20, EC slot 6 = 144) is PMD's pitch for a drum played in music; the
recipe plays each sample at its own 16 kHz.

## 7. A resources block for Rusty

```json
"resources": {"sources": [{"id": "rusty", "kind": "pc98-hdi", "label": "Rusty (PC-98) hard-disk image",
  "accept": [
    {"id": "jpn", "label": "Japanese (C-Lab)", "game_code": "PC98-RUSTY", "folder": "RUSTY",
     "files": {"JO.EXE": "25c21c494bb8b7eb1f6664ba13d34ea4042a6ee3a9596169b72e6df3d9b6b111"}},
    {"id": "en", "label": "English patch (46 OkuMen v1.0.3)", "game_code": "PC98-RUSTY",
     "files": {"JO.EXE": "94a543108e0770ad92ead333334672bdfe851569d5fcac4119db123ac8596804"}}]}],
 "files": [
  {"name": "raw/rusty/PAGE0.TBL", "from": "rusty", "get": {"path": "PAGE0.TBL"},
   "sha256": "17e630cafe100037264659d5ec8dd3c1d0c2eaf4d74cf0afe8f495678c862f93"},
  {"name": "raw/rusty/PAGE0.DAT", "from": "rusty", "get": {"path": "PAGE0.DAT"},
   "sha256": "62f422a691d8ab6f4ff2be031e62e5114dee2baf3e46ef97b81394baf27c1109"},
  {"name": "raw/rusty/BG1.RGB", "from": "rusty", "get": {"path": "BG1.RGB"},
   "sha256": "9c6933fb2b5a72e30445b8367f579bb8b9915f10681edc020faca829ba0e522f"},
  {"name": "raw/rusty/VOICES.PPL", "from": "rusty", "get": {"path": "VOICES.PPL"},
   "sha256": "e80428b52c5c488007d3b19566a57e9365cd267d34f4f9c2eb75f41708d8cb06"},
  {"name": "raw/rusty/VOICES.PPT", "from": "rusty", "get": {"path": "VOICES.PPT"},
   "sha256": "c41ccf6113a0ecffda02c28bbb20696655f02b1c5ffa8e28408b9fc0d66a8007"}],
 "make": []}
```

A PC-98 disk has no game code: `game_code` here is only the name recipes use (`"rom": "PC98-RUSTY"`), and the
release is the first accept entry whose files' sha256 match. `folder` is where that release keeps the game; every
path of the variant (its checks and each file's `get`) is under it. **`"folder": "*"`** searches the whole disk
instead: each path (a file's name, or its name with its last folders) is looked for in every folder, root first, and
the copy whose sha256 matches is taken, so a mod needs to know neither the folder nor where the file sits on the disk
(`Pc98Hdi.search`, `resources.read_in`). For `origin: "game"` on PAGE0 or PAGE1 take `JO.EXE` too, with a sha256 per release:
`{"jpn": "25c21c49...", "en": "94a54310..."}` (the accept entries' values above). The player picks the `.hdi` (or `.nhd`, or a
`.zip` holding one); a `.rar` or `.7z` is refused with "unzip it". More sha256 pins: `PAGE1.TBL`
`21a23b261fa31084995750a2813828495f8102f26408c96e0630ed75a8032798`, `PAGE1.DAT`
`1c9e8a4472806611bb89cd640a580ca48d06e1e90758a4c42dfd2fdff20e9777`, `GAMES.PPS`
`72ed52b8406170190d18d7aed1fa1c611b1b9512016548ad9ccbb6372fdacf8f`, `KIME.TBL`
`e2c2111a7edc7beade0ec7c18a36857f9cb5603c2a04bb978a4f4ef4f2760983` (the rest: sha256 of the player's own file).

## 8. Not done here

- Turning the animation tables (section 4) into HoD animations: `tools/pc98_anim.py` prints them, a modder writes
  the character's or enemy's animation from them. The objects' behaviour (the rest of `ENEMY<n>.COM`), the tick rate,
  and the names of the two unnamed states.
- `.MAP` (stage maps), `.ANI` (the visual scenes' animations), `.MAG` / `.MGX` (pictures: the MAKIchan graphic
  format), `FONT.DAT`, `.M` / `.M2` (PMD music). They unpack (section 3) but nothing reads them.
- The Julius host template and Rusty's sub-weapons (the rest of Dana's request 9).
