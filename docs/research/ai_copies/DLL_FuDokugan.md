# Decapiclops (`DLL_FuDokugan`), its own AI decoded (2026-11-29)

Image base 0x89180000. [seen] unless marked; the existing decoding, rechecked at the addresses below. Used by
`tools/hodlib/ai_originals/dlc_DLL_FuDokugan.json`.

## States (think 0x89191B68, +17600 0..7)
- Position each frame = base +17640/+17644 + offset +17648/+17652 (no physics).
- **0 setup** 0x89191D20: room probes in 8 px steps, turn points +17772 / +17776 (16 px from the left wall, 32 from
  the right); partner lookup by name (DLL_FuKyokotsu, DLL_FuRyukibi), 10 tries each.
- **1/2 wait** 0x89192C68: +545 == +544 -> a move message, 1.5 s (1.0 when `vt+0x40`, s16, Hard) then state 4;
  every 15 s (+17680) with +17704 > 1 (both heads) -> sweep after 1.5 s.
- **4 fly** 0x89192378: 60 / 80 px/s, bob sin(2 pi t / 1.5) * 36; look frame 5: eye turn every 0.3 s, shot after
  0.7 s; 0x89193558 random target, 0x89193788 eye shot.
- **5 sweep** 0x89192668: 0.5 s, 1 s rise, 8 s at 90 / 130 px/s, 0x89193938 a shot every 0.4 / 0.3 s.
- **6 death** 0x891928E8: its own. **7** 0x89192B88: eases to a target point over +17888 s.
- Heads 0x89193C10: sparkles 9 s / 4 s, +17704 counts them; shot power flag 1 / 17 / 33.

**Full behaviour (2026-12-03):** a clone with "Its base's own AI" (or "plus mine") runs all of its own code. The clone
engine links its partners anywhere in the level, or lets it fight alone: `FUMA_TRIO_LINK.md`. The AI copy (the script) is
only for "Only my AI".

## New shots
- Eye shot 0x89193788 and sweep shot 0x89193938: ShotReq type 0, id 86 (Fugu DLC's Decapiclops eye shot), aimed at
  the target / straight down. Script lines kept as comments: `# shoot "dokugan eye"`.

## Online
The host picks targets and moves and sends them as messages.

## Sounds
None of its own.
