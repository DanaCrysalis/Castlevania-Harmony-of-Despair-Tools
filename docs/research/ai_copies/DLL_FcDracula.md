# The Count (`DLL_FcDracula`), its own AI decoded (2026-11-29)

Image base 0x8BF00000 (the DLC boss slot). [seen] unless marked; the existing decoding (sources in the JSON),
rechecked at the addresses below. Used by `tools/hodlib/ai_originals/dlc_DLL_FcDracula.json`.

## States (think 0x8BF12800 -> 0x8BF129A8, +17604, table 0x8BF01DB8)
- **0 measure**: waits for +545 == +544 (a player in his room), measures the room's columns. **1 rise**
  0x8BF12EA0: a part rises 44 px at 14.67 px/s (3 s).
- **2 teleport** 0x8BF12F50: fades out, glides unseen to a random column in 1.5 s (1 s when `vt+0x40`, s16, Hard),
  fades in facing the player or away from a near edge. **3 dash** 0x8BF131B0: 400 px/s to the room edge behind him
  (chance 4000 / 10000; 8000 on Hard, from 0x8BF149B8).
- **4 hellfire** 0x8BF13348 + 0x8BF15328: shot 11/6, 5 shots -0.87..-0.26 rad, 700..500 px/s (Hard: a second
  volley of 7).
- **5 transform** 0x8BF135B8 at HP <= 60% (0x8BF15068), 1.5 + 0.5 s.
- **6 hops** 0x8BF13888 (table 0x8BF01D2C), **7 leap** 0x8BF13B78, **8 flame waves** 0x8BF13F30, **9 charge**
  0x8BF14100, **10 far spell** 0x8BF145F0 (when the player leaves his room), **11** death (its own).
- Decisions 0x8BF148E8 (0.5 s pause), 0x8BF14C58 true form (4000 / 6400, 2000 + |dx| * 15.625 capped 9500).
- Online: the host decides; message queue +17900.

## Sounds
None of his own in the decision code read.
