# Ryukotsuki (`DLL_Ryukotsu`), its own AI decoded (2026-11-29)

DLL image base 0x8BF00000 (shared by the four DLC bosses). Offsets decimal (DLL mirror object). [seen] unless marked.
Builds on the earlier pass (the JSON's sources); this pass added the sounds, the room rule, Hard and the 16 px steps
as position jumps.

## Init 0x8BF11B38

- HP thresholds: +17688 = 80 % of max HP (form 2), +17692 = 60 % (form 3). Speeds table 0x8BF31188: pause 0.4 s
  (0.3 on Hard = s16 = vt+64, the +560 flag), walk 59.94 (89.91), hop vy -299.7 (-329.67), form-2 walk 29.97,
  third-form step 16 px. Start point +17704/+17708.

## Think 0x8BF11FF8 (jump table 0x8BF01D28 over +17600)

- 0 wait 0x8BF13060: +545 == +544 once, then 1 s -> 2.
- 2 form 1 0x8BF13138: hop repeated while its count <= 1, else (Rand >> 3) & 3 avoiding the last move; walk 1 s;
  hop vx = side * 3 x walk, vy = hop vy; vanish (flicker, unhurtable, x = 3724 + n * 62.2857 of its stage at 0.75 s);
  breath (shot 11/4 at 0.5 s).
- 3-4 burst 0x8BF137D0 / 0x8BF13938 with 0x8BF129E8: **sound 40**, 1.5 s, anim 2, **sound 53**, 1.5 s, anim 3,
  **sound 53** [the exact frames of the two 53s: inferred], 1 s.
- 6 form 2 0x8BF13A38: walk 29.97 px/s 1 s; breaths at 0.5 - 15/59.94 s, from (16, -34) or (16, -17).
- 7-8 second burst 0x8BF13EF0 / 0x8BF14030 (sound 40); reform at the start point, facing left.
- 10 form 3 0x8BF14140: weights 0x8BF01E8C (100 / 400 / 250 / 250 of 1000) with the repeat rules; 0x8BF14800
  16 px position steps; 0x8BF14858 slam (**sound 301**; on Hard a falling object 0/88 above the player); fire fan
  0x8BF14AE8 / 0x8BF14D08 (11/4 from (50, -130)); rain 0x8BF15138 / 0x8BF15210 (0/86, 0/88, 0/89 at spaced x of
  its stage, x 3710-4180).
- 11 dying 0x8BF14700 (its own).

## Sound call

`0x8BF17378(this, id, &pos)`, the sound vector +236 push. Ids: 40 burst, 53 rebuild, 301 slam.

## New shots

- Ryukotsuki fire: shot type 11, id 4 (DLC "Ryukotsuki" pack, `DLL_Ryukotsu`): its breath and fire fan. Script:
  `# shoot "ryukotsuki fire"`.
- Ryukotsuki rocks: shot type 0, ids 86 / 88 / 89 (same DLC): the slam's falling object (88) and the rain. Script:
  `# shoot "ryukotsuki rock"`.
