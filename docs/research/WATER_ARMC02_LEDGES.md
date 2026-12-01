# Water, armc02 and moving ledges: what the game code does

This report comes from static analysis of the game code (the default.xex image that harmonyrecomp runs) and the
game's data files. The game was not run, so nothing here has been checked in play. Confidence tags as in LUCK.md:

- **[code]**: read directly from the game's instructions.
- **[data]**: read directly from a shipped data file.
- **[inferred]**: a reasonable reading that the code does not fully prove.

Addresses like `823B7518` are guest (PowerPC) addresses in `work/re/default_image.bin`.

---

## 1. Short answers

### 1.1 Water: switch → sluice → sluiceWater

**What it is.** Chapter 1's water is a fixed two-pool scene built entirely into the game code:

- **Pool A** (upper) covers x 1104–1392, y 1408–1568. It is full when the stage starts. **[code]**
- **Pool B** (lower) covers x 1296–1712, y 1776–1904. It is empty when the stage starts. **[code]**
- The **sluice** is a 64 px hatch in pool A's floor at x 1328–1392, y 1568. It is solid while closed. **[code]**
- When the switch is hit, the hatch opens. After 0.18 s the sluice sends a trigger to sluiceWater, which starts the drain. **[code]**
  - Pool A empties linearly over *T* + 5 s. *T* is the length of the waterfall's "start" animation (time for the
    falling water to reach the bottom).
  - Pool B starts filling after *T* and is full 5 s later.
  - A waterfall falls from the hatch into pool B.
  - Three floating props drift along with the water. They use `data/gimmick/ahiru/p_drift.opd`, whose sheet holds a
    log, a crate, apples and chicks; which ones appear wasn't traced. **[code + data]**
- The surface waves are drawn by the gimmick itself, with sprite strips cut to exactly 288 px (pool A's width) and
  416 px (pool B's width). The waterfall strip is 64 × 336 px: the hatch width, and the drop from y 1568 to y 1904.
  **[data]**

**Where the water area and level come from.** They are hard-coded constants in sluiceWater's code (`823B54D0`, vector
constants at `821F9500`–`821F9570`). There is no per-stage table and no stage-id check. sluice and sluiceWater read no
parameters at all: their parameter reader is the empty function `825F4170`. Their own x/y are ignored. The hatch
position (1328, 1568), its sounds and the waterfall position are constants too. **[code]**

**How it raises or drains.** The switch sends *on/off* (message 522) to its child. The sluice opens on 522-*on* or on a
plain trigger (521). It then sends 521 to its own children. sluiceWater starts on 521 or 522-*on*. Every frame it does
three things: **[code]**

1. Works out each pool's surface: *bottom − level × height*.
2. Moves an invisible **water collider** to (x0, surface)–(x1, bottom).
3. Publishes the two rectangles to a per-stage global for other code to read.

**What makes a player or a merman "in water".** A point is in water when either of these holds: **[code]**

- **(a)** The stage's collision cell there has bit **0x08** set. Code `0x08` is a full water cell; the slope codes
  with 0x08 are part-water.
- **(b)** A collider with the **water flag (8)** is registered in the **room that contains the point**.

Players test a probe point from their body box each frame (`IsWaterAt`, `823C2340`). Players also accept water
colliders registered in room 0. Mermen (`fm68`) test the top and bottom of their sprite box. They look only in the
point's own room. Chapter 1's collision has no 0x08 cells, so its water exists only as the two colliders that
sluiceWater moves around. Mermen and the players' splash effects also read the published rectangles: to know which pool
they are in, to follow a falling surface, and to place splashes.

**Would it work unchanged under another stage id?** Yes. No code in this chain reads the stage, package or chapter
number. Resources come from the base game (`data/gimmick/sluice`, `data/gimmick/ahiru`). The per-stage global is
rebuilt at every stage start. It works in stage31_99 at Chapter 1's coordinates if these hold:

1. **The nesting is kept**: `switch`, then `+sluice`, then `++sluiceWater`. Each gimmick only triggers its own children.
2. **The rooms match.** Each pool's collider is registered once, in the room at the pool's **centre**: (1248, 1488)
   for A and (1504, 1840) for B. Water is only found where the query point lies in that same room. Every cell of pool
   A must carry the room id of cell (1248, 1488), and every cell of pool B that of (1504, 1840). The hatch's solid
   collider goes into the room at (1328, 1568). In Chapter 1 this works: all of pool A is room 26, all of pool B is room
   34, and the hatch is in room 26. "Rooms from the game" keeps this. **Auto rooms breaks it.** With one room per
   16 × 12-cell screen (256 × 192 px), pool A spans four rooms and pool B two, so only the quarter of A at x 1104–1279,
   y 1408–1535 and the half of B at x 1296–1535 would be water.
3. **The collision shapes the pools** as in Chapter 1, with the walls and floors and an open column under the hatch.
   The code assumes this geometry and never checks it.
4. **The switch starts off** (Chapter 1: `00000001 00000001 00000000 …` = look B, one use, starts off). A one-use switch
   that starts *on* sends *off* on its only hit, and the sluice ignores *off*.
5. Both difficulty lists carry the gimmicks (Chapter 1 has them in Normal and Hard).

Nothing the editor fails to write is involved. The only thing tied to stage00_00 is the geometry: the code, the art and
the sounds all assume Chapter 1's room at those exact coordinates.

### 1.2 armc02 is a bat, not an armour

**What it is.** armc02 is a **small hanging bat**, black with dark-blue wings: 16 × 16 px while hanging and up to
16 × 32 px in flight. Its frames are named
`YABA_00`–`0B`. Its animations are: **[data + code]**

- `A_YABA_0`: hanging, folded. This is the "dot" the editor shows.
- `A_YABA_1`: twitching awake.
- `A_YABA_2`: flapping flight.

Its behaviour: **[code]**

1. **On activation it hangs itself under a ceiling.** It probes upward from where it was placed, in growing steps
   (0, 1, 3, 6, 10 … px above the start: each step one pixel longer, up to ~4,950 px in total), until a probe lands in a
   solid cell. Solid here means a cell with the "blocks from below" bit 0x02 (for example 0x03, 0x43, 0x47), or a solid
   collider. It then sets itself just under that cell. Jump-through platforms (0x21, 0x25) don't count. Outside the
   level counts as solid, so with nothing above it ends up hanging from the **top edge of the level**. If its start
   point is already inside solid, it is pushed down 1–32 px instead and can stay buried in a thick wall. All 31 shipped
   armc02 sit 0–29 px under a solid cell, with flags 0 and params 0.
2. **It wakes when a player comes close underneath.** The zone is 0–160 px below it, from 32 px behind to 200 px ahead
   (by its facing), **in the same room**. It twitches for two loops of `A_YABA_1` (about 0.6 s). Then it flies toward
   the player's side on a wavy path, speeding up within 0.1 s to a random 60–120 (probably px/s; 120–180 with a game
   flag that is probably Hard mode).
3. **It disappears when it leaves the room it spawned in.** It fades out over about 1 s (alpha 255 − 240·t), then
   hides and is removed for good.

It needs no parameters, flags, parent object or stage-specific resource. Its files are base-game
(`data/opd/enemy/armc02`). The editor's enemy heap table, measured in game, lists it at 66,803 bytes.

**Why a placed one stays invisible.** These are the likely reasons, most likely first:

1. **It doesn't stay where it was placed.** Placed at standing height, as the remake's "armours" were, it climbs to the
   first solid cell above. In the remake the interior floors are jump-through and much of the castle is empty, so it
   climbs past them, possibly to the level's top edge, far above the player. If its point started inside a solid floor,
   it is pushed into the floor's mass.
2. **If it does hang near the player, it leaves at once.** A player standing within 160 px below it, in the same room,
   wakes it in about 0.6 s. That can happen during the stage fade-in. In a 256 × 192 auto room it crosses the room edge
   almost immediately, fades and is deleted.
3. **It is tiny and dark.** It is about 16 px (about 5 px in the zoomed-out view). It is easy to miss, especially when
   you are looking for an armour.

**The remake's "seven brown axe armours" are probably `minoHD`.** Chapter 1 has exactly 7 minoHD: 4 with flags 0 and 3
with flags 1. minoHD is an axe-wielding minotaur (blue in the editor's portrait, whose palettes are known to be off,
see axe_am). Chapter 1's 9 armc02 are bats in rows under ceilings, such as the three at x 1256/1272/1288, y 2224.
**[data, inferred]**

### 1.3 Moving ledges and grab points

**moveFloor.** The editor's field meanings are right, with a few corrections. **[code]**

| Word | Editor says | The code |
|---|---|---|
| w0 Size | 6 options | Correct sizes (table `821D64E8`). Looks: 0 = gold tile 32 × 16; 1 = grey stone ring 48 × 16 (always animated); 2 = teal bowl 32 × 16; 3 = dark iron platform 48 × 16; **4 = the same dark iron platform** with a mirrored gear animation (not a third look); 5 = orange bar 32 × 8 (always animated). (Colours as the game draws them. The first version of these notes named them from pictures made while the palette reader still swapped red and blue: "blue crystal", "green-gold", "blue bar".) Values ≥ 6 act as 0. |
| w1 Path | 0 back and forth, 1 loop | Correct; any non-zero value loops. A loop runs straight from the last point back to point 1. |
| w2 Thin | jump-through (probably) | **Confirmed.** Non-zero: collider type 1 (stand-on-top only, i.e. jump-through). 0: type 3 (solid from every side). Chapter 1 uses 1 everywhere. |
| w3 Speed | px/s, negative backwards | Confirmed: \|w3\| px/s. Negative + back-and-forth **starts at the last point**. Negative + loop starts at point 1 and goes round backwards. |
| w4 Trigger | waits for its trigger | Confirmed: non-zero starts stopped. A trigger (521) toggles run/stop; on/off (522) runs on *on* and stops on *off*. |
| w5… Points | x, y pairs | Confirmed: signed 16-bit x and y of the platform's **top-centre**. With points, the gimmick's own x/y are ignored. Without points it is a still ledge at x/y (Chapter 1's #68 is one). |

**moveFloor vs moveFloor2.** They are the same gimmick with one difference: **where the collider lives**. **[code]**

- moveFloor registers it in the room containing its start point. It can't be stood on once it moves into another room.
- moveFloor2 registers it in room 0, which every query also checks, so it works across rooms.

All 72 shipped moveFloors keep their whole path inside one room. The single shipped moveFloor2 (stage00_08 #26)
crosses from room 13 to room 6. **[data]**

**magnetHook.** A magnetHook is a list of grab points (x, y pairs from word 0). The hook sprite (common sprite set,
animation 0x2F) is drawn at each point, and each point becomes a small collider. These are almost certainly Shanoa's
Magnes points **[inferred]**. All colliders are registered in the room of the **gimmick's own x/y**, so keep that in
the same room as the points. 37 of the 38 shipped hooks do; Chapter 1 puts it on, or 100 px above, the first point.
**[code + data]**

**elevator.** The elevator's position is not per stage and not taken from its x/y. Its single parameter picks one of
**two hard-coded shafts** (table `821D51B8`; values ≥ 2 act as 0): **[code + data]**

| w0 | Used by | Shaft x | Stops (y) | Starts at | Door colliders |
|---|---|---|---|---|---|
| 0 | stage00_00 (Chapter 1, the teal cage lift) | 2616 (cage 2568–2664) | 224 and 1744 | 224 (top) | top: both sides; bottom: right side |
| 1 | stage00_07 | 3256 | 1200 and 1728 | 1728 (bottom) | 1200: right side; 1728: left side |

It reacts only to *on/off* (522): *on* sends it to the lower stop, *off* to the upper one. Its cage colliders are global
(room 0). Its door colliders are in the room at (shaft x ± 48, stop y − 48). The editor's label for option 1 ("chapter 1
tower") is wrong: that is stage00_07's shaft.

**drawBridge.** The drawBridge has no parameters and ignores its x/y. It is **hard-coded to Chapter 1**: hinge at
(1383, 1192), a 96 px plank, collider in the room at (1383, 1192), sounds at the hinge. It starts raised (standing up)
and each trigger (521 or 522, *on/off* ignored) flips it. Lowered, it reaches 96 px to the left of the hinge.
**[code]**

---

## 2. Evidence

### 2.0 How this was read

The REA tools were tried first, but none of them can analyse this target on this machine:

- REA's Ghidra lane on Windows accepts "native PE and explicitly selected raw 6502 targets only". `open_binary` with
  `raw-binary` offers no PowerPC option, and an ELF32 wrapper built from the image was refused with
  `target_format_unsupported`.
- Its rizin and objdump lanes are not installed.
- Even its PowerPC lane on other hosts pins the 32-bit `PowerPC:BE:32:default` language, which cannot decode the
  64-bit (`std`/`ld`/`rldicl`) and VMX128 instructions this code is full of.

So the code was read with the project's own tools on the same image the `work/re` scripts use:

- `tools/ppc.py`: capstone over `work/re/default_image.bin`, plus its xref and callers searches.
- The recompiled sources' per-instruction comments (`external/Harmony-of-Despair/generated/default`), for the VMX128
  instructions capstone can't decode.
- `hodlib.sprites`, to render the opd sprites.

The pseudocode below was hand-decompiled from that disassembly.

Names given here: `g_Map` = `[8291D918]` (stage collision and rooms); `g_GimmickWorld` = `[8291D8FC]`;
`RoomAt` = `823C3150`; `CellCodeAt` = `823C31D8`; `Gimmick_AddCollider` = `82372CF8`; `Map_AddCollider` = `823C40F8`;
`Collider_Enable` = `823C3360`; `Map_UpdateColliderShape` = `823C4220`; `FindColliderAt` = `823C3F30`;
`IsWaterAt` = `823C2340`; `PlaySoundAt` = `82250AD8`.

### 2.1 The collider system (shared by water, hatch, platforms, lift, bridge)

**Registering.** A gimmick registers a collider with `Gimmick_AddCollider(this, shape, flags, room)`. That calls
`Map_AddCollider`, which appends it to `room`'s list and returns the handle `room << 24 | index`. **[code]**

**Updating.** `Map_UpdateColliderShape(handle, shape)` only replaces the shape. It never moves a collider to another
room. `Collider_Enable(handle, on)` clears or sets bit 31 of its flags. **[code]**

**Collider flags**, from the queries that ask for them: **[code]**

| Flag | Meaning | Asked for by |
|---|---|---|
| 1 | can be stood on | `823C2D80` (floor below) |
| 2 | blocks from below and the sides | `823C2468`/`823C2720` (walls), `823C29C8` (ceiling) |
| 8 | water | `IsWaterAt` |

So collider type 3 is solid and type 1 is jump-through. Cell codes use the same bits: 0x03 solid, 0x21 platform, 0x08
water.

**Queries.** **[code]**

- `FindColliderAt(map, x, y, mask)` (`823C3F30` → `823C3FB8`) checks the colliders of `RoomAt(x, y)` and then those of
  room 0. It skips colliders with flag bits 0xC0000000 (disabled).
- `ColliderAtInRoom(x, y, mask)` (`823C4300`) checks **only** `RoomAt(x, y)`.
- `RoomAt` is the high byte of the hit-grid cell.
- `CellCodeAt` returns the low byte, or a dynamic per-cell override byte. Out of bounds it returns **3** (solid).

### 2.2 sluiceWater

Gimmick registry entry `821D7C20`; create `823B52B0` → ctor `823B5308` (vtable `821E7C88`). The parameter reader
(vtable +0x48) is the base `825F4170`, an empty function. **[code]**

**Setup** (vtable +0x08, `823B54D0`):
- It loads `data/gimmick/sluice/p_hd_sluice0.opd` and the shader `dchd_constant_color`.
- It copies these vector constants into the two pool records (record = this+0xF0 and this+0x118, stride 0x28):

```c
// 823B54D0, hand-decompiled. Constants: 821F9500=1776 9510=1296 9520=1712 9530=1904
//                                       9540=1568 9550=1408 9560=1104 9570=1392; [821BE488]=160, [821C0708]=128
A.active = 1; A.height = 160.0f; A.level = 1.0f;
A.x0 = 1104; A.y0 = 1408; A.x1 = 1392; A.y1 = 1568;      // this+0x108..0x114
B.active = 0; B.height = 128.0f; B.level = 0.0f;
B.x0 = 1296; B.y0 = 1776; B.x1 = 1712; B.y1 = 1904;      // this+0x130..0x13C
for (i = 0; i < 3; i++) {                                // floating props
    prop = new(0x70); prop->sprite = Opd("data/gimmick/ahiru/p_drift.opd");
    prop->rectA = A.rect; prop->rectB = B.rect; drift_init(prop) /*823B7488*/; props.push(prop);
}
```

**Colliders** (vtable +0x10, `823B5898`):

```c
for each pool P: if (P.collider == -1 /*first frame*/) {
    room = RoomAt((P.x0+P.x1)*0.5, (P.y0+P.y1)*0.5);        // [821F88C0] = 0.5
    P.collider = Gimmick_AddCollider(this, Box(P.rect), /*flags*/ 8, room);   // li r5,8
}
every frame: Map_UpdateColliderShape(P.collider, Box(P.x0, P.y0 /*surface*/, P.x1, P.y1));
             Collider_Enable(P.collider, this->visible() && P.active);       // vtable +0x4C
```

**Update** (vtable +0x1C, `823B5B60`; `state` = this+0xE4, `t` = this+0xE8):

```c
case 0: wait for resources; props_setup() /*823B6298: this->delay = length of the waterfall 'start' anim*/;
        PublishWater(); place_props(); state = 1;
case 1: if (this->triggered /*+0x140*/) { t = 0; state = 2; this->total = this->delay + 5.0f; /*[821D8700]*/
            start props drifting; this->sfx = PlaySoundAt(0x19C, 1328, 1568); }
case 2: t += dt;
        A.level = clamp(1 - t / this->total, 0, 1);
        B.level = clamp((t - this->delay) * 0.2f /*[82103D38]*/, 0, 1);
        PublishWater();
        if (t >= this->total) { state = 3; t = 0; stop sound; }
case 3: t += dt; if (t >= 0.3f /*[821C1240]*/) stop the spray;   // then idles in state 4
always: surfaces() /*823B6400: P.y0 = P.y1 - P.level*P.height; P.active = P.level*P.height > 1e-5*/;
```

**Message handler** (vtable +0x40, `823B6260`): message 0x209 (521) sets `triggered`. 0x20A (522) sets it only if the
message's *on* byte is set. **[code]**

**Publishing** (`823B7518`) writes into `g_GimmickWorld`:

- `+0x64` = mode: 1 before the drain, 2 while draining, 3 after.
- `+0x68..0x74` = pool A (x0, surface, x1, y1); `+0x78..0x84` = pool B.

**Readers.**

- `GetWaterMode` (`82377280`) returns +0x64.
- `GetWaterRect(i, &tl, &br)` (`823772F0`) returns pool A for i = 0 in modes 1 and 2, and pool B for i = 1 in modes 2
  and 3.
- `g_GimmickWorld` is allocated anew at every stage start: `82592B18` → `new(0x128)` → ctor `82376CE8`, which sets
  +0x64 = 0. It is freed at stage end (`82592540`). **[code]**

**Art sizes** (`p_hd_sluice0.opd`): **[data]**

| Frames | Size | Matches |
|---|---|---|
| waves `10`–`17` | 288 × 8 | pool A's width |
| waves `20`–`27` | 416 × 8 | pool B's width |
| waterfall `start1_*`–`start9_*`, `loop1`–`4` | 64 × 23 … 64 × 336 | hatch width; drop from y 1568 to y 1904 |
| `tobira` (hatch) | 64 × 64 | hatch |

The drift sheet has `maruta` (log), `box`, `apple0`–`5` and `hiyoko0`–`b` (chick).

### 2.3 sluice (the hatch)

Create `823B4AD8` (vtable `821E7BE0`); parameter reader `825F4170` (none). **[code]**

**Collider** (vtable +0x10, `823B4C28`): `Gimmick_AddCollider(this, Box, 3, RoomAt(0x530 = 1328, 0x620 = 1568))`. The
box is x 1328–1392 (`[821F9580]` = 1328, `[821F9570]` = 1392), y Y…Y+16, where Y = this+0x100: 1568 while closed, 1648
once open. It is enabled while byte this+0x104 is set.

**Update** (vtable +0x1C, `823B4E00`):

1. State 1 waits for `this+0xF0` (set by a message), then plays `PlaySoundAt(0xE8, 1328, 1568)`.
2. After 0.18 s (`[821DA298]`) it calls `823B51E8`, clears +0x104 (the hatch collider turns off) and plays sound 0xE6.
3. The hatch opens over about 0.3 s ([0xEC] goes 0.15 → 1).

**Children.** `823B51E8` walks the children list (this+0xD4…0xD8) and posts each child a message with id 0x209.

**Messages** (vtable +0x40, `823B50C8`): 0x209, or 0x20A with *on*, sets +0xF0.

**Draw** (`823B5100`): parts 0x32/0x33 of the sluice opd at x 0x530 = 1328, y = this+0xFC and this+0x100.

### 2.4 "In water" for players and mermen

**`IsWaterAt(x, y)`** (`823C2340`):

```c
if (FindColliderAt(g_Map, x, y, /*mask*/ 8, 0, 0)) return 1;        // room of (x,y), then room 0
c = CellCodeAt(g_Map, x, y);
if (!(c & 0x08)) return 0;
if (!(c & 0xC0)) return 1;                                          // full water cell (0x08)
return point_is_in_the_water_part_of_this_slope_cell(c, x, y);
```

**Players.** In the per-frame update (`82446AD8`), the player computes a probe point from its body box (`82448730`,
stored at +0x8EC/+0x8F0). It passes `IsWaterAt(probe)` to the body component's virtual +0x1B4, the in-water flag
**[inferred name]**. Splashes are separate (`8244D6E8`):

- It tests `IsWaterAt` at the body's edges.
- If `GetWaterMode()` is non-zero, it picks pool 0 or 1 with `82453CE8`/`82453E60` (both use `GetWaterRect`).
  Otherwise it uses index 2 (static water).
- It spawns a splash object (`8223DD90`). The splash's updates (`8223EF18`, `8223F428`) follow that pool's surface
  through `GetWaterRect`. **[code]**

**Mermen** (`fm68`, factory `822DF310`):

- **In water.** `822E1368` and `822E1490` test a point at the top and the bottom of the sprite box. A point counts when
  `CellCodeAt(…) & 0x08`, or when `ColliderAtInRoom(x, y, 8)` finds a water collider (`li r5,8`; room of the point
  only). `822E15B8` combines the two. The merman's state machine (`822E0F98`) dives into its swim states when that test
  passes, and returns to land when it fails.
- **Which pool.** `822E1EC0` returns 0 if the merman is inside pool A's published rectangle, 1 for pool B, and 2 for
  none (always 2 when `GetWaterMode()` is 0).
- **Surface and splash.** `822E1B00` keeps it at the falling surface. `822E1C88` spawns the splash and plays sound 0x10.
  **[code]**
- **In Chapter 1** all 6 mermen sit in the pools: (1324, 1500) and (1262, 1440) in pool A, and four at y 1904 on pool
  B's floor, dry until the drain. **[data]**

### 2.5 Chapter 1 data and the stage-id question

**Collision and rooms in stage00_00.** **[data]**

- Cell codes present: 0x00 0x01 0x03 0x04 0x21 0x25 0x35 0x41 0x43 0x45 0x47 0x81 0x85 0x87 0xA1 0xA5 0xA7. **None has
  bit 0x08.**
- Rooms: all of pool A is room 26; all of pool B is room 34; (1328, 1568) and the switch (1120, 1312) are in room 26.

**Static water in other stages.** Static water (bit 0x08) is used elsewhere: **[data]**

- stage00_03: 0x08 × 1784, plus slope water 0x49 0x4B 0x4D 0x4F 0x89 0x8D 0x8F 0xA9 0xAD 0xAF.
- stage00_09: 0x08 × 69.
- stage00_10: 0x08 × 107.
- stage00_11: 0x08 × 286.

**No stage dependency.** **[code]**

- The only globals read by sluice, sluiceWater and switch are the allocator (`[828F57A4]`), `g_Map`,
  `g_GimmickWorld`, the shader lookup (`[8291CF6C]`) and the message manager (`[8291D9F0]`). None is a stage, package or
  chapter number.
- Gimmick creation (`82377770`) looks the class up by name in a map filled from the 57-entry registry at `821D7AC8`
  (`82377588`). It counts leading `+` signs as depth and links each gimmick to the previous one at depth − 1 (vtable
  +0x6C). There is no stage filter.

### 2.6 armc02

**Class.** Factory `822C7F90` allocates 0xF3E0 bytes. The ctor `822C7E38` calls the enemy ctor `8223FBB0(this,
"armc02")` (string `821E165C`); vtable `821E2D68`. **[code]**

**Files.** `data/opd/enemy/armc02/{p_armc02.opd, f_armc02.csr, c_armc02.col}`. **[data]**

- Frames `YABA_00`–`YABA_0B`, about 16 px wide.
- Animations: `A_YABA_0` = frame 10 held 161 ticks; `A_YABA_1` = frames 10, 11; `A_YABA_2` = 13-key flight.
- Rendered, it is a small black bat with blue wings (frames 10/11 are the folded, hanging pose).
- The opd header is "t950508".

**Activation.** The enemy base update `82240CB0` loads the model, sets "active" (+0x116), then calls vtable +0x68 once.
For armc02 that is `822C7FE0`. **[code]**

```c
// 822C7FE0, tail. Runs while byte +0xF3BD ("placed") is 0. pos = part-0 position = this->pos(+0x58) + part offset.
for (i = 0; i < 100; i++) {
    p = Enemy_PartPosition(this);                 // 822400E0
    this->pos = (p.x + 0, p.y - i);               // cumulative: 0,1,3,6,10,... px up from the start
    p = Enemy_PartPosition(this);
    d = CeilingDepthAt(p.x, p.y);                 // 823C29C8: how far to push down out of solid (flag-2 collider
    if (d > 0) {                                  //   or cell with bit 0x02; out of level = code 3 = solid); 0 = open
        this->pos = (p.x, p.y + d);  this->placed = 1;  break;
    }
}
```

**Update** (vtable +0x70, `822C85C0`; state = this+0xF3A4): **[code]**

| State | What happens |
|---|---|
| 0 | → 1 |
| 1 | `Enemy_TargetInBox(pos, target, …)` (`8224EEB8`): box dx −32…+200 when facing right (+0x78 > 0), otherwise −200…+32; dy 0…160 (`[821BE488]`); the **same room** is required (`RoomAt` of both). On a hit: animation 1, state 2. |
| 2 | Count animation-1 loops; at 2: animation 2, state 3. Direction is toward the target's side. Speed is a random 60–120 (`[0xF3D0]` = rand(600…1200) × 0.1), or 120–180 when the flag `[82223348()+0xFC4]` is set. Wave amplitude/rate 1.0 ± 0.3 / 0.05 (2.0 ± 0.3 / 0.1 with that flag). |
| 3 | Fly: velocity ramps at 10 × speed per second up to speed, plus a sine bob. When `RoomAt(position) != RoomAt(spawn point +0x50/+0x54)`: alpha = 255 − 240·t (`[82103B5C]`); at 0 → state 5. Sound 0x9E. |
| 4 | Death (vtable +0x88 `822C9378`): sound 0x9F → 5. |
| 5 | +0x15 = 0 (not shown), +0x1D2 = 1 (removed). |

**Shipped placements.** **[data]** For each armc02, the distance from its point up to the first solid cell:

| Stage | Count | px below a solid cell |
|---|---|---|
| stage00_00 | 9 | 5 or 17 |
| stage00_05 | 4 | 1 |
| stage00_09 | 4 | 1 |
| stage00_03 | 14 | 0–29 |

All have flags 0 and params 0, and they sit in tight rows: Chapter 1 x 1256/1272/1288 at y 2224; stage00_09
x 4560–4624 at y 2704.

**Chapter 1's enemy counts (Normal).** **[data]**

| Enemy | Count |
|---|---|
| axe_am | 22 |
| nirus | 13 |
| ya_skl | 11 |
| armc02 | 9 |
| honeb | 9 |
| **minoHD** | **7** |
| fm68 | 6 |
| amala | 5 |
| boosk | 5 |
| eye | 5 |
| fafni | 1 |

### 2.7 moveFloor and moveFloor2

**Parameter reader** (`8239BEB8`, shared by both):

```c
this->x = x; this->y = y;
this->type   = w0 < 6 ? w0 : 0;          // +0xFC
this->loop   = w1 != 0;                  // +0x100
this->speed  = abs(w3);                  // +0x104, px/s (8239C2D0: step = speed * dt)
this->running= w4 == 0;                  // +0x108
this->back   = w3 < 0;                   // +0x109
this->thin   = w2 != 0;                  // +0x10A
points = (x16, y16) pairs from word 5 on;
if (!points) { pos = (x, y); index = -1; }                       // still ledge
else { index = (back && !loop) ? last : 0; pos = points[index]; }
```

**Next point** (`8239CA60`):
- Going forward past the end: a loop wraps to point 0; otherwise it turns round (`back = 1`).
- Going backward past the start: a loop wraps to the last point; otherwise it turns round.
- With fewer than two points, or index −1, it never moves.

**Messages** (`8239C918`): 0x209 toggles `running`; 0x20A sets `running = on`.

**Collider** (`8239C178`):
- Flags are `0x20000000 | (thin ? 1 : 3)`.
- Room is `vtable+0x78() ? RoomAt(pos) : 0`. moveFloor's +0x78 is `82220020` (`li r3,1`); moveFloor2's is `825F4168`
  (`li r3,0`). Their vtables are otherwise identical (`821E6A80` vs `821E6B00`, entries +0x00…+0x74 equal).

**Size table** (`821D64E8`), bytes (animation, frame when stopped, w, h):

| Type | Animation | Frame when stopped | w × h |
|---|---|---|---|
| 0 | 0 | 3 | 32 × 16 |
| 1 | 1 | none (keeps animating) | 48 × 16 |
| 2 | 2 | 12 | 32 × 16 |
| 3 | 3 | 16 | 48 × 16 |
| 4 | 4 | 16 | 48 × 16 |
| 5 | 5 | none (keeps animating) | 32 × 8 |

**Draw** (`8239C7E8`): when stopped and the "frame when stopped" value is ≥ 0 it draws that frame; otherwise it plays
the animation. The animations in `data/gimmick/movef00/p_movef00.opd` are `movef00` (gold tile), `movef01`
(grey stone ring), `movef02` (teal bowl), `move03_left` and `move03_right` (both the dark iron platform, with
frames 16/17/18 vs 16/19/20), and `movef04 albus` (orange bar). The origin is the top-centre (frame box −w/2…w/2,
0…h). **[code + data]**

**Rooms in shipped data.** 72 of 72 moveFloors keep every point in one room. The one moveFloor2 (stage00_08 #26,
points (2656, 1200) → (2656, 1056)) runs from room 13 to room 6. Chapter 1's 12 moveFloors: #57 (room 22), #58
(room 41), #59–#61 (room 13), #62–#67 (room 5), and #68, a still ledge with no points. **[data]**

### 2.8 magnetHook

**Parameter reader** (`82398B60`): stores its own (x, y) as int16 at +0xE8 and a list of int16 (x, y) points from all
parameter words. It loads `data/opd/common/p_com00.opd`.

**Colliders** (`82398EE8`): `room = RoomAt(this.x, this.y)`. For each point it calls `Gimmick_AddCollider(this,
PointShape /*class 821E1934, kind 2*/, 0x40000000, room)`. **Draw** (`82398E00`): animation 0x2F at each point.
**[code]**

**Shipped data.** 37 of 38 shipped hooks have every point in the anchor's room. The exception is stage00_07 #36:
anchor (1512, 1184) in room 17, four points at x 192 in room 1. Whether that one works can't be told without running
the game. **[data]**

### 2.9 elevator

**Parameter reader** (`823B1740`):

```c
i = w0 < 2 ? w0 : 0;  E = &table_821D51B8[i];      // 36-byte entries
this->floor = this->target = (E->startsLow != 0);  // +0xF8, +0xFC
this->y = this->floor ? E->yLow : E->yHigh;        // +0xF4
for floor f in 0..1, side s in 0..1:
    door[f][s].present = E->doors[2*f + s] != 0;   // bytes at E+0x15
    door[f][s].closed  = (f == this->floor) ? 0.0f : 1.0f;
```

**Table** (`821D51B8`), as words; pointers lead to lists of y values used for the rope and shaft drawing
**[inferred]**: **[data]**

```
entry 0: startsLow 0, x 2616, yHigh 224,  yLow 1744, 480.0f, doors 01 01 | 00 01, ptrs 821D5168 / 821D5180
entry 1: startsLow 1, x 3256, yHigh 1200, yLow 1728, 480.0f, doors 00 01 | 01 00, ptrs 821D5198 / 821D5198
```

**Colliders** (`823B1918`):
- Two cage colliders, type 3, in **room 0**.
- Door colliders (type 3) at x ± 48 (16 × 96 px), each in `RoomAt(x ± 48, stopY − 48)`.

**Messages** (`823B2F20`): only 0x20A, which sets `target = on`. **Files**: `data/gimmick/elev0/p_hd_elev0.opd` and
`hd_elev0_rope.dds`.

**Shipped uses.** stage00_00 #53 switch (2448, 224), starts *off*, → #54 elevator w0 0. stage00_07 #66 switch
(3072, 1774), starts *on*, → #67 elevator w0 1. In both, the switch's starting state matches the lift's starting stop.
**[code + data]**

### 2.10 drawBridge

**Create** (`823AFE58`): state +0xF0 = 2, angle factor +0xEC = 1.0. The parameter reader is `825F4170` (none).

**Collider** (`823B0048`): `Gimmick_AddCollider(this, LineShape /*821E1948, kind 3*/, 3, RoomAt(0x567 = 1383,
0x4A8 = 1192))`.

**Shape** (`823B0F48`): θ = angle × 90°. The tip is computed as (1383 − 96·sin(θ + 90°), 1192 − 96·sin θ), that is
(1383 − 96 cos θ, 1192 − 96 sin θ). `822D2870` is a sine: it reduces by π/2 and uses the sin/cos polynomials by
quadrant. The constants are `[821DFACC]` = 1383, `[821DFAD0]` = 1192, `[821D0CC4]` = 96 and `[821F9100]` = 122, the
last probably the chain. With θ = 90° at the start the tip is at (1383, 1096), standing up; with θ = 0 it is at
(1287, 1192), lying to the left.

**Update** (`823B0188`): sounds 0xFB and 0xFC at (1383, 1192).

**Messages** (`823B0D80`): 0x209 or 0x20A, when idle, set `cmd = (state == 2) ? 1 : 2`. Each trigger flips it.

**Files**: `data/gimmick/bridge/p_bridge.opd`. **Shipped**: only stage00_00 #56, under switch #55 at (1488, 1152).
**[code + data]**

---

## 3. What the editor and its export would need

### Water
1. **Offer the water as a fixed Chapter 1 set, not loose gimmicks.** Insert it as a prefab: the switch at
   (1120, 1312) with Chapter 1's params, then `+sluice`, then `++sluiceWater`. Draw the fixed footprint as a locked
   overlay: pool A 1104–1392 × 1408–1568, pool B 1296–1712 × 1776–1904, the hatch 1328–1392 at y 1568, and the waterfall
   down to y 1904. Hide x/y for sluice and sluiceWater (both are ignored).
2. **Level check before export**, when sluiceWater is present:
   - every cell of pool A has the room of (1248, 1488), and every cell of pool B the room of (1504, 1840);
   - the hatch column's room is that of (1328, 1568);
   - the nesting is switch, then sluice, then sluiceWater;
   - the parent switch starts *off* (or sends 521).
3. **Optionally, fix the rooms automatically on export**: with Auto rooms, give the two pool rectangles the room id of
   their centre cell.
4. **Static water already works**: the collision value `0x08` makes water anywhere, for players and mermen, with no
   gimmick. Rename "Special 0x08" to **Water**, and optionally add the slope-water codes 0x49/0x4B/0x4D/0x4F/0x89/0x8D/
   0x8F/0xA9/0xAD/0xAF. The water's look must then come from tiles.
5. **Hint for merman placement**: a merman swims only where its sprite's top or bottom point is in water (0x08 cells or
   a pool, in the same room). Elsewhere it just walks.

### armc02
1. **Call it what it is** in the enemy list: "bat (hangs under a ceiling)". Use a flight frame (YABA_05/06) or the
   flight animation as its portrait.
2. **Snap it to a ceiling on placement**: put its point 1–16 px under the nearest cell with bit 0x02 above the click.
   Warn when there is none within ~136 px (it would climb, possibly to the level's top edge), or when the point is
   inside solid (it would be pushed down, maybe into the wall).
3. **Explain its behaviour in the inspector**: it wakes when a player is 0–160 px below it (200 px ahead, 32 px behind)
   in the same room, and it vanishes about 1 s after leaving its room. **Warn when it sits in an auto room**: it
   disappears almost at once.
4. **Fix the Chapter 1 remake**: the 7 brown axe-wielders are most likely `minoHD` (check in game). Put armc02 bats in
   rows just under the ceilings, where the original's are.
5. **Export**: nothing missing (no params, flags, parent or resources needed).

### Moving ledges and grab points
1. **MOVE_FLOOR spec**:
   - Size labels: 0 gold tile 32 × 16; 1 grey stone ring 48 × 16 (always animated); 2 teal bowl 32 × 16;
     3 dark iron platform 48 × 16; 4 the same platform, mirrored gear animation; 5 orange bar 32 × 8 (always animated).
     Values ≥ 6 act as 0.
   - "Thin" → "Jump-through (stand on top only)", confirmed. Off means solid from below too.
   - Speed tip: negative starts at the last point (back and forth) or goes round backwards (loop).
   - Points: the top-centre of the platform. x/y are unused when points exist, and make a still ledge when there are
     none.
2. **Room check for moveFloor**: warn when any path point is in a different room from the start point (the platform
   can't be stood on there). Offer to switch the gimmick to **moveFloor2** (same parameters, global collider).
3. **magnetHook**: its own x/y choose the room for every hook. Default it to the first point and warn when points are in
   another room.
4. **elevator**: correct the option labels:
   - 0 = Chapter 1 shaft: x 2616, stops y 224 (start) and 1744.
   - 1 = stage00_07 shaft: x 3256, stops y 1200 and 1728 (start).
   - ≥ 2 acts as 0.

   Draw the fixed shaft as an overlay. Note that it reacts only to on/off (on = lower stop), and warn when its switch's
   starting state doesn't match the start stop.
5. **drawBridge**: no fields. Draw the fixed hinge (1383, 1192) and the 96 px plank as an overlay. Any trigger flips it.

### Things only a game-code change could do
None of these is needed to use the gimmicks at Chapter 1's coordinates. They are requirements for an upstream copy of
the game code; the runtime must not be patched.

- **R1 Movable water**: sluiceWater and sluice read the two pool rectangles, their heights and the hatch position from
  parameters instead of constants (`821F9500`–`9580`, `821BE488`, `821C0708`, 0x530/0x620). They would also need
  waves and waterfall art that tiles instead of the fixed 288 / 416 / 64 × 336 strips. Smaller ask: register the water
  colliders in room 0 (as moveFloor2 does) so pools can span rooms.
- **R2 Movable lift**: the elevator reads its x, stops and doors from parameters instead of the two-entry table at
  `821D51B8`.
- **R3 Movable drawbridge**: the drawBridge reads its hinge, length and direction from parameters.
- Moving platforms across rooms need no change, because moveFloor2 already exists.
