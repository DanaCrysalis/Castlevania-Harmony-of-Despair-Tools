# Collision probes: cell read, floor probe, ceiling probe

Behavioural spec of three Harmony of Despair collision functions, exact enough for a byte-exact C++ port
(swapped in at runtime by a DLL) and for adding new cell shapes. The two wall probes
(`sub_823C2468`, `sub_823C2720`) are covered elsewhere.

Source: PowerPC comment lines in `external/Harmony-of-Despair/generated/default/`
(`sub_823C31D8` in `harmonyrecomp_recomp.103.cpp`, `sub_823C2D80` in `.45.cpp`, `sub_823C29C8` in `.60.cpp`,
`sub_823C21A8` in `.14.cpp`, helpers `sub_823C3150`, `sub_823C3F30`, `sub_823C3FB8`, `sub_823C4410`).
Constants read from `work/re/default_image.bin` (base 0x82000000).

Tags: **[code]** = read in the PPC; **[inferred]** = deduced, not proven; **[doc]** = taken from another
research note in this repo.

Conventions used below: `x`, `y` are signed 32-bit pixel coordinates (world space of the stage), `y` grows
downward. `xl = x & 15`, `yl = y & 15` (raw low 4 bits, `clrlwi rX,rY,28`), which for negative values equals
`x - 16*floor(x/16)`. All integer math is 32-bit two's complement.

---

## 1. The stage (map) object

Global pointer: `Stage* g_stage = *(Stage**)0x8291D918` [code] (`lis r11,-32110` / `lwz rX,-9960(r11)`;
0x82920000 - 0x26E8 = 0x8291D918). In the image the word is 0 (set at runtime) [code].

| offset | type | meaning | tag |
|---|---|---|---|
| +4 / +8 | `List**` begin / end | per-room array of collision-object lists (4-byte elements; index = room number). Element `L`: `L+20` / `L+24` = begin / end of an array of `Obj*` | [code] (sub_823C3FB8) |
| +16 | `Header*` | `u16 width` at Header+4, `u16 height` at Header+6, in cells | [code] |
| +20 | `u16*` | main cell array, row-major, index `cy*width + cx`. **Low byte = collision code, high byte = room number** | [code] |
| +24 | `u8*` | override layer, same dimensions, byte per cell, index `cy*width + cx`; may be NULL | [code] |

Room number lookup `sub_823C3150(stage, x, y)` returns `(cell16 >> 8) & 0xFF` with the same bounds handling as
below (off-map / NULL array give 3 → room 0) [code].

### 1.1 `sub_823C21A8(x, y, value)` — write the override layer [code]

```
r3 = x, r4 = y, r5 = value (u8)
s = g_stage; if (!s) return; if (!s->layer24) return;
cx = floordiv16(x); cy = floordiv16(y);
if (cx < 0 || cx >= hdr->width || cy < 0 || cy >= hdr->height) return;
s->layer24[cy*width + cx] = (u8)value;
```

---

## 2. `sub_823C31D8` — raw cell read

**Signature** [code]: `u8 CellAt(Stage* r3, int x /*r4*/, int y /*r5*/)` → `r3` = collision code (0..255).
Leaf function (saves only r31). Does **not** read the global; the stage is passed in r3 (callers pass
`g_stage`).

```
u8 CellAt(Stage* s, int x, int y) {
    // --- main layer (u16) ---
    u32 main;
    if (s->cells20 == NULL) main = 3;                        // [code]
    else {
        int cx = floordiv16(x), cy = floordiv16(y);          // see below
        main = 3;
        if (cx >= 0 && cx < hdr->width && cy >= 0 && cy < hdr->height)   // signed compare vs u16
            main = s->cells20[cy*width + cx];                // lhzx, 16-bit
    }
    // --- override layer (u8) ---
    u32 ov;
    if (s->layer24 == NULL) ov = 0;
    else {
        (same cx, cy, bounds)  ov = 0 if off-map, else s->layer24[cy*width + cx];
    }
    if ((ov & 0xFF) != 0) return (u8)ov;   // override wins when non-zero
    return (u8)main;                       // low byte only: the room byte is dropped
}
```

`floordiv16(v)` [code]: `v >= 0 ? v >> 4 : (v - 15) / 16` where the division is `srawi 4` + `addze`
(truncate toward zero). Net effect: `floor(v / 16)` for all v (e.g. -1 → -1, -16 → -1, -17 → -2).

Bounds [code]: off-map (any side) or no main array → main code **3** (floor+ceiling = solid). Off-map in the
override layer → 0 (no override). So off-map reads always return **0x03** (the override is off-map too).
If the main array is NULL but the override exists, an in-bounds non-zero override byte is still returned. Width/height are u16, compared signed against cx/cy.

Override semantics: an override byte of 0 cannot clear a cell; it means "use the main layer" [code].

---

## 3. Collision objects (shared by both probes)

Both probes first ask `sub_823C3F30(stage, x, y, mask, exclude, passthrough)` for a dynamic collision object
(moving platform / gimmick body) containing the point [code]:

```
Obj* FindObj(Stage* s, int x, int y, u32 mask, Obj* exclude, u8 passthrough) {
    u8 room = RoomAt(s, x, y);                               // sub_823C3150
    Obj* o = ScanRoom(s, room, x, y, mask, exclude, passthrough);   // sub_823C3FB8
    if (!o && room != 0) o = ScanRoom(s, 0, x, y, mask, exclude, passthrough);
    return o;
}
ScanRoom: if (room >= (s->end4 - s->begin4)/4) return NULL;
  for each Obj* o in list[room]->[+20 .. +24):
     u32 f = o->flags4;                         // Obj+4
     if (f & 0xC0000000) continue;              // disabled
     if (!(f & mask)) continue;                 // mask 1 = floor probe, 2 = ceiling probe
     if (passthrough && (mask & 1) && (f & 1) && !(f & 2)) continue;   // one-way object
     if (exclude && exclude->id0 == o->id0) continue;                  // compares *(u32*)exclude vs Obj+0
     if (PointInShape(&(float)x,(float)y, o)) return o;                // sub_823C4410
  return NULL;
```

Shape = `*(Shape**)(Obj+8)`; `Shape+4` = type [code]:

| type | shape (floats) | floor depth `d` (float) | ceiling depth `d` |
|---|---|---|---|
| 1 | box, corners (+8,+12) and (+16,+20) | `y - min(S12, S20)` | `max(S12, S20) - y` |
| 2 | circle, centre (+8,+12), radius +16 | `y - (cy - sqrt(r² - (cx-x)²))` | `(cy + sqrt(r² - (cx-x)²)) - y` |
| 3 | quad = triangles (+8,+16,+24) and (+24,+8,+32) (vec2 each) | `sub_823C4708(0, &out, &pt)` | `sub_823C4708(1, &out, &pt)` |
| other | — | vector at 0x8291DF80 (all 0.0 in the image) → 0 | same |

The sqrt is the VMX `vrsqrtefp` + one Newton step with 0.5 (vector at 0x821F88C0 = {0.5,0.5,0.5,0.5}), with
the "input == 0 → 0" select; a port should use the same approximation for bit-exactness [code]. `x`, `y` are
converted with `fcfid`+`frsp` (int → double → float) [code]. `sub_823C4708` (type 3) was not analysed.
Point-in-shape: type 1 `sub_825FF700`/`sub_825FFA78`, type 2 `sub_823C5920`, type 3 `sub_825FFC58` twice
(not analysed) [code].

Integer conversion: `fctiwz` (truncate toward zero) of `d` [code]. Floor uses `step = -1 - trunc(d)`, ceiling
uses `step = trunc(d) + 1` [code].

---

## 4. `sub_823C2D80` — floor probe

**Signature** [code]:
`int FloorProbe(int x /*r3*/, int y /*r4*/, Obj** outObj /*r5, may be NULL*/, u8 passthrough /*r6*/)`.
Stage comes from the global `*(Stage**)0x8291D918` (read once at entry, r27). No stage parameter.

**Return** [code]: a signed y displacement `<= 0` in pixels: how far the point (x, y) must move **up** to leave
the floor. `0` = the point is not inside floor. The caller adds it to y (see §6). After a full-cell push the
point lands on the **last empty pixel row above** the solid (row 15 of the cell above, i.e. cell top − 1).
It never looks **down**: an empty cell at (x, y) returns 0 at once; the walk only goes **up** (to the cell
above) while the point is still inside solid, until more than 16 px have been accumulated.

`passthrough` (r6, only its low byte is tested) [code]: when non-zero, a floor cell must also have bit 0x02,
i.e. one-way platforms (code has 0x01 without 0x02) are ignored. Passed on to `FindObj` too. [doc] Enemy code
sets it for "fall through platforms" (ENEMY_AI.md).

```
int FloorProbe(int x, int y, Obj** outObj, u8 passthrough) {
    Stage* s = g_stage;
    int acc = 0;                                   // r30
    if (outObj) *outObj = NULL;
  loop:                                            // 0x823C2DC8
    Obj* o = FindObj(s, x, y, 1, NULL, passthrough);   // NOTE: called even if s == NULL
    int step;
    if (o) {
        step = -1 - trunc(d_floor(o, x, y));       // table in §3
        goto add;
    }
    u8 c = s ? CellAt(s, x, y) : 0;
    if (!(c & 0x01)) return acc;                   // not floor
    if (passthrough && !(c & 0x02)) return acc;    // one-way floor ignored
    if (c == 0xFF) { step = -1 - yl; goto add; }   // full block, special-cased first
    u32 slope = c & 0xC0;
    if (slope && !(c & 0x02)) goto floor_slope;    // floor slopes: 0x01 set, 0x02 clear
    int kind;                                      // 0 = full, 1 = top half, 2 = bottom half
    if (c & 0xC4)            kind = 0;
    else if (!(c & 0x20))    kind = 0;
    else                     kind = (c & 0x10) ? 2 : 1;
    if (slope /* and c&2 */) return acc;           // ceiling slope: not a floor
    step = -1 - yl;
    if (kind == 2) {                               // 0x30: rows 8..15 solid
        if (step > -8) return acc;                 // yl < 7 -> above the half
        return acc + step + 8;                     // = acc + 7 - yl (lands on row 7); RETURNS, no loop
    }
    if (kind == 1 && step < -8) return acc;        // 0x20: rows 0..7 solid; yl > 7 -> in the empty half
  add:                                             // 0x823C30C0
    acc += step;
    y   += step;
    if (outObj && o) *outObj = o;                  // last object hit wins
    if (acc >= -16) goto loop;
    return acc;

  floor_slope:                                     // 0x823C30F0
    int xx  = (c & 0x04) ? 15 - x : x;             // bit 0x04 mirrors (not hazard here)
    int off = (c >> 2) & 0x0C;                     // ((c>>4)&3)*4
    int sh  = (c >> 6) - 1;                        // 0,1,2 for slope 1,2,3
    int h   = ((xx & 15) >> sh) + off;             // sraw (arithmetic)
    int r   = h - yl + acc - 1;
    return r < 0 ? r : 0;                          // min(r, 0); RETURNS, no loop
}
```

Notes:
- Slope meaning [code]: rows `yl >= h` of the cell are solid; the push lands on row `h - 1`. So `h` is the
  depth of the surface **from the top of the cell** (the existing docs call it "height"). Without 0x04 the
  surface goes down to the right (h grows with x); with 0x04 it goes up to the right. h ranges 0..27
  (off up to 12, plus up to 15); values ≥ 16 mean that column is empty in this cell.
- `xx` for the mirrored case is `15 - x` on the full x, then `& 15`: identical to `15 - xl` [code].
- Half cells and hazard: `c & 0x04` (with no slope bits) forces kind 0, so 0x24/0x34-style codes are full
  cells [code]. Bit 0x08 (water) has no effect here [code].
- Loop bound [code]: continues while `acc >= -16`. A cell walk therefore ends after at most two cells
  (worst case `-16 - 16 = -32`). Slope and kind-2 cells return immediately; full cells, 0xFF, kind-1 pushes
  and object pushes continue upward.
- Object pushes [inferred]: if an object is found with the point above its surface, `step` can be ≥ 0 and
  move the point down; FindObj only returns objects containing the point, so in practice d ≥ 0.
- NULL stage [code]: the tile path treats it as code 0, but `FindObj` is called first with the NULL pointer
  (it reads stage+20/+16). Every caller seen checks `g_stage` before calling, so a port may early-return 0.

---

## 5. `sub_823C29C8` — ceiling probe

**Signature** [code]: `int CeilProbe(int x /*r3*/, int y /*r4*/, Obj** outObj /*r5, may be NULL*/)`.
No flags argument (FindObj gets mask 2, exclude NULL, passthrough 0). Stage from the global.

**Return** [code]: signed y displacement `>= 0`: how far the point must move **down** to leave the ceiling;
0 = not in ceiling. After a full-cell push the point lands on the **first empty row below** the solid
(row 0 of the cell below, i.e. cell bottom + 1). Walks only downward while still inside solid, while
`acc <= 16`.

```
int CeilProbe(int x, int y, Obj** outObj) {
    Stage* s = g_stage; int acc = 0;
    if (outObj) *outObj = NULL;
  loop:                                            // 0x823C2A0C
    Obj* o = FindObj(s, x, y, 2, NULL, 0);
    int step;
    if (o) { step = trunc(d_ceil(o, x, y)) + 1; goto add; }
    u8 c = s ? CellAt(s, x, y) : 0;
    if (!(c & 0x02)) return acc;                   // ceiling needs bit 0x02 (bit 0x01 irrelevant)
    if (c == 0xFF) { step = 16 - yl; goto add; }
    if (c & 0xC0) goto ceil_slope;                 // every slope with 0x02 is a ceiling slope
    int kind = (c & 0xC4) ? 0 : !(c & 0x20) ? 0 : (c & 0x10) ? 2 : 1;
    step = 16 - yl;
    if (kind == 1) {                               // 0x20: rows 0..7 solid
        if (step < 8) return 0;                    // yl > 8: NOTE returns 0, not acc
        return acc + step - 8;                     // = acc + 8 - yl (lands on row 8); no loop
    }
    if (kind == 2) {                               // 0x30: rows 8..15 solid
        if (step > 8) return 0;                    // yl < 8: NOTE returns 0, not acc
        return acc + step;                         // lands on row 0 of the next cell; no loop
    }
  add:                                             // 0x823C2CD8
    acc += step; y += step;
    if (outObj && o) *outObj = o;
    if (acc <= 16) goto loop;
    return acc;

  ceil_slope:                                      // 0x823C2D08
    int xx = (c & 0x04) ? 15 - x : x;
    int off = (c >> 2) & 0x0C, sh = (c >> 6) - 1;
    int h = ((xx & 15) >> sh) + off;
    int r = h - yl + acc + 1;
    return r >= 0 ? r : 0;                         // max(r, 0); no loop
}
```

Notes:
- Ceiling slope [code]: rows `yl <= h` solid, push lands on row `h + 1`.
- Asymmetry with the floor probe [code]: the half-cell "outside the solid half" exits return **0** in the
  ceiling probe but **acc** in the floor probe. Only matters when a previous iteration pushed (acc > 0) and
  landed at yl > 8 / yl < 8 — possible only after an object push, since tile pushes land on row 0.
  A byte-exact port must keep it.
- Kind-1 boundary: yl = 8 → step 8 → returns acc + 0. Kind-2: yl = 8 → step 8 → returns acc + 8.

---

## 6. Cell-code summary as the probes see it [code]

| code pattern | floor probe | ceiling probe |
|---|---|---|
| `!(c & 1)` | empty | depends on bit 0x02 |
| `!(c & 2)` | — | empty |
| 0xFF | full block (checked before anything else) | full block |
| 0x01 alone (+0x08 etc.) | full cell, one-way (ignored when passthrough) | empty |
| 0x03 (off-map value) | full cell | full cell |
| slope bits 0xC0 set, 0x01 set, 0x02 clear | floor slope (rows ≥ h solid) | empty |
| slope bits set, 0x02 set | **not floor** (returns acc), even with 0x01 | ceiling slope (rows ≤ h solid) |
| no slope, 0x20 set, 0x10 clear, 0x04 clear | top half (rows 0..7) | top half |
| no slope, 0x30, 0x04 clear | bottom half (rows 8..15) | bottom half |
| no slope, 0x04 set | full cell (half bits ignored) | full cell |

Slope fields [code]: `c >> 6` = 1, 2, 3 → x step 1/1, 1/2, 1/4 px per px; `(c >> 4) & 3` × 4 = start depth;
`0x04` = mirror; `0x02` = ceiling vs floor; `0x01` must be set for the floor probe to see it at all.
Free bit combinations for new shapes [inferred]: in the floor probe, every branch is decided by bits
0x01, 0x02, 0x04, 0x10, 0x20, 0xC0 and the exact value 0xFF; bit 0x08 is never tested by these two probes.

---

## 7. Typical callers of the floor probe (how the result is used)

The probe has ~123 call sites. Representative ones:

1. **`sub_8225B150` (0x8225B178)** [code]: wrapper used by enemy scripts:
   `return g_stage ? sub_823C2D80(x, y, NULL, 0) : 0;` (x, y passed through in r3/r4). [doc] ENEMY_AI.md calls
   it the "floor service" (Hannya, Higuruma, Beelzebub).
2. **`sub_82249EF8` (0x8224A098)** [code]: snaps a point to the floor:
   `push = sub_823C2D80((int)fx, (int)fy, NULL, 0); if (push != 0) fy = (float)push + fy;`
   The new position `(fx, fy + push)` is returned (packed in r10 / `ld r10,128(r1)`). This is the plainest
   proof that **new_y = y + result** and the point ends at the last empty row above the floor.
3. **`sub_82240348(obj, dy, force)` (0x822403B4)** [code]: "is there floor at dy below the feet?". If
   `!force` and the cached flag `obj+293` is set, returns `obj+294`; otherwise
   `push = sub_823C2D80((int)obj->x88, (int)obj->y92 + dy, NULL, 0)` and returns `push < 0 ? 1 : 0`
   (returns 1 when there is no stage). [doc] ENEMY_AI.md: `sub_82240348(this,1,0)` writes the airborne
   byte +67.
4. **`sub_82243EA8` (0x82244090)** — enemy movement [code]: probes the feet point at `(x, y + 1)` with
   `passthrough` = the object's fall-through byte (+300; `li r6,1` at 0x8224408C when set). The result is
   kept only when it is ≥ −16, else replaced by 0 (signed compare trick at 0x82244098..0x822440AC) [code,
   exact condition inferred from the sequence]. A standing object therefore reads **−1** (feet on row 15 of
   the air cell, probe lands on row 0 of the floor cell). [doc] The later push is applied one pixel short
   (0x822457D0).
5. **`sub_82243EA8` (0x82244A30)** [code]: loops over the feet points (count at +432) probing with
   `passthrough = 1`; the first point whose result is `< 0` (inside floor) ends the loop and is stored at
   +296; i.e. the sign alone is used as an "in floor" test.

Ceiling-probe callers use it symmetrically (`new_y = y + result`, result ≥ 0); [doc] ENEMY_AI.md: the
enemy head point is queried at `y − 1`; wrapper `0x8225B110` → `sub_823C29C8(x, y, NULL)`.

---

## 8. Porting checklist

- Keep the read order: object lookup first on every loop iteration, then the tile.
- `CellAt` must return the override byte when non-zero, else the low byte of the u16 cell; off-map = 3.
- Use `floor(v/16)` for cell indices but raw `v & 15` for in-cell offsets (also for negative v).
- Floor: continue while `acc >= -16`; ceiling: while `acc <= 16`.
- Slopes and half cells return immediately (no further walk); full cells, 0xFF and objects loop.
- Ceiling half-cell exits return 0, floor half-cell exits return acc.
- Float paths: `fcfid/frsp` int→float, VMX rsqrte + one Newton step for circles, `fctiwz` truncation.
