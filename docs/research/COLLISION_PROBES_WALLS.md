# Wall collision probes: `sub_823C2468` and `sub_823C2720`

Status: research only (2026-11-22). Goal: a spec exact enough for a byte-exact C++ port (swapped in by the proxy) and
for adding new cell shapes (left/right half blocks, 8×8 quarters). Source: the PowerPC comment lines of
`external/Harmony-of-Despair/generated/default` (`harmonyrecomp_recomp.12.cpp` 2468, `.63.cpp` 2720, `.8.cpp` 3F30)
and constants read from `work/re/default_image.bin`.
Marks: **[code]** read in the instructions; **[inferred]** reasoning, not proven; **[data]** read from the image.
The cell read `sub_823C31D8` and the floor/ceiling probes are covered elsewhere.

## 1. Summary

| | `sub_823C2468` | `sub_823C2720` |
|---|---|---|
| Side of the actor that probes | left side (actor moving left into a wall) | right side (moving right) |
| Push direction | positive: move right | negative: move left |
| Full cell | `16 - (x & 15)`: the point lands on the first px right of the cell | `-1 - (x & 15)`: the point lands on the last px left of the cell |
| Slope cells handled (only when r6 != 0) | slope codes **with** bit 0x04 | slope codes **without** bit 0x04 |
| Direction code passed to the platform shape tests | 3 | 2 |
| Platform box result | `trunc(max(s.f8, s.f16) - x)` | `-1 - trunc(x - min(s.f8, s.f16))` |

Both: 0 = free. The result is an integer number of px to add to the probe point's x to get it out of the solid. [code]

## 2. Signature [code]

```
int32_t WallProbe(int32_t x /*r3*/, int32_t y /*r4*/, CollObj** outObj /*r5, may be NULL*/, uint8_t slopes /*r6, low byte tested*/);
```

- `map` = the stage pointer at guest `0x8291D918` (`lis r11,-32110; lwz r31,-9960(r11)`).
- `*outObj` (when `outObj != NULL`) always receives the platform object found by step 1, or NULL (it is written at
  the common exit, also when the result came from the cell grid).
- Return value in r3, a signed int. Callers sign-extend it (`extsw`) and convert to float.
- Saved regs r25-r31 via `0x827566ac` / `0x827566fc` (save/restore helpers); 176-byte frame.

## 3. `sub_823C2468` (left side, push right) in C [code]

```c
int32_t sub_823C2468(int32_t x, int32_t y, CollObj** out, uint8_t slopes)
{
    Map* map = *(Map**)0x8291D918;
    int32_t r = 0;
    CollObj* obj = sub_823C3F30(map, x, y, /*mask*/2, /*exclude*/NULL, /*flag*/0);   // §5
    if (obj) {
        Shape* s = obj->shape;                 // *(obj + 8)
        float pt[4] = { (float)x, (float)y, (float)x, (float)x };   // r1+80 (only [0],[1] matter)
        float res[4];
        switch (s->type) {                     // *(int32*)(s + 4)
        case 1:                                // box
            res[0] = fmaxf(s->f8, s->f16) - (float)x;   // vmaxfp(f8 splat, f16 splat) - x
            break;
        case 2: sub_823C44D0(3, res, pt); break;   // r3 = 3, r4 = &res (r1+96), r5 = &pt (r1+80), r6 = s (still in r6)
        case 3: sub_823C4708(3, res, pt); break;
        default: memcpy(res, (void*)0x8291DF80, 16);  // 16 zero bytes in the image [data] -> 0
        }
        r = (int32_t)res[0];                   // fctiwz: truncate toward 0
        goto done;
    }
    uint32_t c = map ? sub_823C31D8(map, x, y) : 0;   // r3; note: map == NULL -> c = 0
    if (!(c & 0x02)) goto done;                // r = 0
    c &= 0xFF;
    if (c == 0xFF) { r = 16 - (x & 15); goto done; }
    if (!(c & 0xC0)) {                         // plain cell
        int kind;                              // 0 full, 1 top half, 2 bottom half
        if (c & 0xC4)        kind = 0;         // here only bit 0x04 can be set: hazard -> always full
        else if (!(c & 0x20)) kind = 0;
        else                 kind = (c & 0x10) ? 2 : 1;   // cntlzw trick
        r = 16 - (x & 15);
        int yy = y & 15;
        if (yy <= 8) { if (kind == 2) r = 0; }   // bottom half: free in rows 0..8
        else         { if (kind == 1) r = 0; }   // top half:    free in rows 9..15
        goto done;
    }
    // slope cell (c & 0xC0)
    if (!slopes) goto done;                    // r = 0
    if (!(c & 0x04)) goto done;                // this side handles only slopes with bit 0x04
    {
        int off = (c >> 2) & 0x0C;             // rlwinm 30,28,29: (c & 0x30) >> 2 = 0, 4, 8, 12
        int sh  = (c >> 6) - 1;                // 0, 1, 2
        int yy = y & 15, xx = x & 15;
        if (off > yy) { r = 16 - xx; goto done; }          // above the slope's start: full wall
        int A = ((16 << sh) - (off << sh)) + xx - 16;
        int B = (16 << sh) - (yy << sh) - 1;
        if (A > B) goto done;                  // r = 0 (signed compare)
        r = (B - A + 1) & 15;                  // clrlwi 28: a value of 16 becomes 0
    }
done:
    if (out) *out = obj;
    return r;
}
```

Notes [code]:
- The half test uses `<= 8` / `> 8`, so a **top half (0x20) blocks rows 0..8 (9 rows)** and a **bottom half (0x30)
  blocks rows 9..15 (7 rows)** for this probe. x never matters except for the distance.
- Bit 0x04 on a plain cell (hazard, e.g. 0x26, 0x36) makes the half a full block for the wall probe.
- A 0x01-only cell (floor, no 0x02) never blocks sideways. One-way ledges 0x21/0x31 lack 0x02: free.
- Slopes: with `slopes == 0` (the usual case, §6) every slope code returns 0 even when it has bit 0x02.

## 4. `sub_823C2720` (right side, push left) in C [code]

Identical prologue, platform lookup, cell read and kind computation. Differences only:

```c
    // platform:
        case 1: res[0] = (float)x - fminf(s->f8, s->f16); break;   // vminfp, then v63 - v62
        case 2: sub_823C44D0(2, res, pt); break;                     // direction code 2
        case 3: sub_823C4708(2, res, pt); break;
        default: res = *(vec*)0x8291DF80;                            // zeros -> r = -1 - 0 = -1
        r = -1 - (int32_t)res[0];                                    // subfic r27,r11,-1 (shared with 0xFF)
    // cell:
    if (c == 0xFF) r = -1 - (x & 15);
    plain: r = -1 - (x & 15); same yy/kind zeroing as §3
    // slopes (still only when slopes != 0):
    if (c & 0x04) goto done;                   // this side handles only slopes WITHOUT bit 0x04
    int off = (c >> 2) & 0x0C, sh = (c >> 6) - 1, yy = y & 15, xx = x & 15;
    if (off > yy) { r = -1 - xx; goto done; }
    int A = (off << sh) + xx;
    int B = yy << sh;
    if (A < B) goto done;                      // r = 0 (signed)
    r = -((A - B + 1) & 15);                   // clrlwi 28 then neg
```

Note the platform's "other type" fallback returns **-1** here (not 0) when the found object has an unknown shape type:
the code shares the `-1 - n` tail. [code]

Slope reading [inferred]: the slope wall test treats rows above `off` as solid (the cell above the slope surface),
and below that a diagonal of gradient 2^sh px across per px down; the `& 15` keeps a result of exactly 16 as 0. The
two probes take opposite slope directions (bit 0x04 is the slope's facing). Only cells with both 0xC0 and 0x02 reach
this path (a ceiling slope [inferred]; floor slopes lack 0x02 and leave at the `c & 2` test).

## 5. `sub_823C3F30`: moving platforms / collision objects first [code]

```c
CollObj* sub_823C3F30(Map* map, int x, int y, uint8_t mask, CollObj* exclude, uint8_t flag)
{
    uint8_t area = sub_823C3150(map, x, y);                  // see below
    CollObj* o = sub_823C3FB8(map, area, x, y, mask, exclude, flag);
    if (!o && area != 0)
        o = sub_823C3FB8(map, 0, x, y, mask, exclude, flag); // retry in area/list 0
    return o;
}
```

- `sub_823C3150(map, x, y)`: u16 grid at `*(map+20)`; width/height = u16 at `*(map+16)+4` / `+6`; cell =
  floor-div by 16 (negative rounds toward −∞: `+(-15)` then `srawi 4`); returns the u16's **high byte**; returns 3
  when the grid pointer is NULL or the cell is outside. (A per-cell "area" index used to pick an object bucket.)
- `sub_823C3FB8(map, idx, x, y, mask, exclude, flag)`: buckets = vector `[*(map+4), *(map+8))` of pointers; if
  `idx >= count` → NULL. Bucket `b = buckets[idx]`; walks the pointer array `[*(b+20), *(b+24))`. For each object
  `o`: skip if `o->flags(+4) & 0xC0000000` (disabled); skip unless `flags & mask` (mask 2 = "blocks sideways", the
  same meaning as cell bit 0x02 [inferred]); the `flag`/bit-1 test is off here (flag = 0); skip if `exclude` and
  `*exclude == *o`; then `sub_823C4410(&pt(x,y as floats), o)` (point inside the object's shape) → return `o`.
- So the wall probes ask: **is the point inside a solid collision object** (moving platforms, lifts, breakable
  walls, gates [inferred])? If yes, the object's shape alone decides the result and the cell grid is **not read**.
- Shape record (`*(o+8)`): `+4` type (1 box, 2 and 3 handled by `sub_823C44D0` / `sub_823C4708`); for type 1 floats
  at `+8` and `+16` (the two x edges, world px [inferred]; `+12`/`+20` the y edges [inferred]).
- A port can call the original `sub_823C3F30` / `sub_823C44D0` / `sub_823C4708` unchanged; only the cell part needs
  new shapes.

## 6. Callers

51 functions call 2468 and 62 call 2720 (counts from COLLISION_SHAPES_SCOPE.md). Call-site tally of r6 within 12
lines before the call: `li r6,0` 43 (2468) / 61 (2720); `li r6,1` 2 / 2 (all in the player-type push-out pair
`sub_82456280` / `sub_82456668`); `mr r6,r5` 1 / 1 (the wrappers `0x8225B080` / `0x8225B0C8` for DLC modules); the
rest set r6 further up. So **slopes are almost always off** for walls. [code]

### 6.1 `sub_82243EA8`: generic actor collide + gravity (enemies with a box) [code]

Points come from `sub_82243B90` (ENEMY_AI.md §1 "Box requests"): wall points at +320 (x, y float pairs, count
+428): x = hw (the half width, positive), y = b − 4, b − 4 − 16i…; so **vertical spacing is 16 px**.
Constants: f2 = 0.0, f30 = 1.0, f3 = −1.0 (`0x821030C4/0x82102FDC/0x821030C8`), f5 = sign(vx) (+1/−1/0, vx from
`sub_82454930(obj+128)`), later f3 = 16.0 (`0x821BDD38`), f31 = 5.0 (`0x821BF6F8`). `r25` = the first vertical push
(feet floor / head ceiling depth, ENEMY_AI.md).

**Moving (vx != 0), 0x8224427C:** for each wall point i, in order:

```
px = trunc(pos.x + (pt.x + 1) * sign);   py = trunc(pos.y + pt.y) + r25;
c  = cell(px, py);       if (c == 0x45 || setA(c) || c == 0x47 || setB(c)) continue;        // slope skip
c2 = cell(trunc(px - sign*16), py); if (c2 in A/B incl. 0x45/0x47) { f4 = 0; continue; }
if ((c & 0xFF) == 3) {   // plain wall+floor cell: two more slope checks
    if (cell(px - sign*16, py - 16) in A/B || cell(px - sign*5, py) in A/B) { f4 = 0; continue; }
}
push = (vx > 0) ? sub_823C2720(px, py, NULL, 0) : sub_823C2468(px, py, NULL, 0);
f4 += push;  if (f4 != 0) break;          // first hitting point wins
```

setA = `sub_82245998` (codes 0x41 0x49 0x4D 0x81 0x85 0x89 0x8D 0xA1 0xA5 0xA9 0xAD 0xC1 0xC5 0xC9 0xCD 0xD1 0xD5
0xD9 0xDD 0xE1 0xE5 0xE9 0xED 0xF1 0xF5 0xF9 0xFD; the caller adds 0x45), setB = `sub_82245A80` (0x43 0x83 0x87 0xA3
0xA7 0xC3 0xC7 0xD3 0xD7 0xE3 0xE7 0xF3 0xF7; the caller adds 0x47). [code for the compares; "returns 1 on a listed
code" inferred]

**Standing (vx == 0), 0x82244640:** right side first: `px = trunc(pos.x + pt.x + 1)`, `py` as above; if
`cell != 0` (any non-zero code) call 2720: result `<= -16` → freeze flag r24 = 1, next point; otherwise (also 0!)
`f4 = result` and **stop, skipping the left side**. If no right point stopped, the left side: `px = trunc(pos.x −
(pt.x + 1))`, non-zero cell → 2468: `>= 16` → freeze, next; else `f4 += result`, stop. (A full cell gives ±16 only at
the cell's far column: xx = 0 for 2468, xx = 15 for 2720.)

**Applying (0x822457D0):** `if (f4 > 0) f4 -= 1; else if (f4 < 0) f4 += 1;` then pos.x += f4 (with the vertical
push), unless frozen (then pos = previous frame's). With the probe point 1 px outside the body (`hw + 1`) this
leaves the body edge exactly touching the wall: right side `pos.x + hw = cellLeft − 1`; left side `pos.x − hw =
cellLeft + 16`. When f4 != 0 and not frozen, `obj+277 = 1` (touched a wall). [code]

### 6.2 `sub_82456280` (right) / `sub_82456668` (left): column scan with slopes on [code; owner inferred]

Takes `this` (r3), f1 = x, f2 = y, r6 = "also handle platform follow-up", r7 = flag. Box offsets in the object:
`+2440` (x edge), `+2436` (top), `+2444` (bottom) (floats, likely the player's or a large actor's body [inferred]).

```
X   = floor(x + this[2440]);  Ytop = floor(y + this[2436] + 1.0);  Ybot = floor(y + this[2444]);
best = 0;
for (Y = Ytop; Y <= Ybot; Y += min(16, Ybot - Y)) {      // rows every 16 px; the last row is always Ybot
    acc = 0; xx = X;
    p = sub_823C2720(xx, Y, &obj, 1);
    if (!r7 && obj && Y == Ybot) break;                    // feet row on a platform: stop
    loop: if (p) { acc += p; xx += p; p = sub_823C2720(xx, Y, &obj2, 1);   // re-probe until free
                   if (obj2 && Y == Ybot && p < 0 && sub_82454AA8(this, xx, Y, 0) in {3,4}) p = 0; }
          ... (repeats while the same platform and acc > -16; r7 != 0 adds a sub_82456150 test: -1 if it fails)
    best = min(best, acc);
    if (Y == Ybot) break;
}
best = max(best, -16);  return x + best;                   // NO 1-px shortening here
```

The right edge pixel `X` ends at `cellLeft − 1`, so `+2440` is an inclusive edge. `sub_82456668` is the mirror with
2468 (r6 = 1 at its call) [inferred from its call sites]; `sub_82456280` calls it at the end when r6 is set and a
platform was hit, keeping the larger x.

### 6.3 Wrappers for DLC modules [code]

`0x8225B080` → `sub_823C2468(x, y, NULL, r6)` and `0x8225B0C8` → `sub_823C2720(x, y, NULL, r6)` (ENEMY_AI.md §3);
`sub_82252E88` (the AI think wrapper) calls both for the AI's own probes at offsets set by the module (zombie:
(−8, −14) and (8, −14)); the module reads +608/+612 non-zero = wall.

## 7. Why the player walks through top halves (0x23) from the side [inferred]

Every caller probes rows **16 px apart** (6.1: b − 4, b − 20, …; 6.2: Ytop+1, +16…, Ybot). A top half blocks only
rows 0..8 of its cell. Standing on the floor below, the lowest probe (feet − 4, or the feet row) lands in rows 9..15
of the 0x23 cell's row, which are free; the next probe up is 16 px higher, in the cell above. So no probe ever
samples rows 0..8 of that cell → no wall. A bottom half (0x33, rows 9..15) is caught by the feet-row probe.

## 8. Defining new shapes (left/right halves, 8×8 quarters) [inferred, design]

Keep the conventions above so all callers keep working:
- 2468 (push right) returns the distance from x to the **first free px right of the solid part**; 2720 (push left)
  returns **−(distance to the last free px left of the solid part)**, i.e. `solidLeft − 1 − x`. 0 = free. Never
  return ±16 or beyond for a sub-cell shape: 6.1 freezes at |r| ≥ 16 and 6.2 clamps at −16.
- With xx = x & 15, yy = y & 15:

| Shape (solid part) | 2468 result when inside | 2720 result when inside |
|---|---|---|
| left half (xx 0..7) | `8 − xx` | `−1 − xx` |
| right half (xx 8..15) | `16 − xx` | `7 − xx` (= `−1 − (xx − 8)`) |
| quarter TL (xx 0..7, yy 0..7) | `8 − xx` | `−1 − xx` |
| quarter TR (xx 8..15, yy 0..7) | `16 − xx` | `7 − xx` |
| quarter BL (xx 0..7, yy 8..15) | `8 − xx` | `−1 − xx` |
| quarter BR (xx 8..15, yy 8..15) | `16 − xx` | `7 − xx` |

  (0 when the point is outside the solid part.) The existing halves split at `yy <= 8`; for quarters pick one rule
  and use the same split in the floor/ceiling probes.
- 6.1 re-checks nothing after the push, and 6.2 re-probes at `x + push`: with the table above a re-probe lands
  outside the solid part (0), so both loops end normally.
- **Vertical sampling gap:** shapes shorter than 16 px can be skipped by the 16-px row spacing exactly like 0x23
  (§7). Quarters (8 px tall) and the existing halves are affected; only a caller change (or probing extra rows in
  the replacement, e.g. also testing y ± 8 inside the replacement for sub-cell shapes) can close it. A replacement
  that probes extra rows changes base behaviour for 0x23, so gate it on the new codes only.
- The raw cell readers (95 callers of `sub_823C31D8`, e.g. 6.1's slope skips and the vx == 0 "cell != 0" test) see
  the new byte as is; give new codes bit 0x02 so the vx == 0 branch and other `c & 2` users treat them as walls.
