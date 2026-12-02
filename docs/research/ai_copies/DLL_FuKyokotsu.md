# Oxocutioner (`DLL_FuKyokotsu`), its own AI decoded (2026-11-29)

Read in the module's recompiled code (`external/Harmony-of-Despair/generated/dll_fukyokotsu/`, the asm comments) on top of
the earlier decode in the file's `sources`. [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_FuKyokotsu.json`. Offsets are the DLL mirror object's (decimal). Units: px, px/s, s;
dt is the think's f1. Common: its room +545, its target's room +544, its home room +543, Hard = s16 (vt+64) / +560.

## Summary of the decode (addresses in the file's sources)

- Think 0x89211E18, state +17600; heads/absorb 0x892136C0 and soul regrowth 0x89213D48 run every frame.
- Setup 0x89211F78 measures its room with probes (8 px steps), 16 floor spots 32 px apart, turn points +17692 /
  +17696 (about 190 px in), finds DLL_FuDokugan and DLL_FuRyukibi by name.
- Wait: +545 == +544 -> pause 1.5 s (1.0 on Hard). Walk 20 px/s (40 on Hard). Attack pick every 1.5 s: souls when
  all slots are back (3.8 s each, 2.8 on Hard; slots 4-5 only after a head), else two hops (vy -250, 0.2 s apart).
- Throw 0x892128C8: one soul every 0.5 s, 6 beats, then 1.0 s. Pillars (both heads): every 3 s, 1.5 s wind-up, 5 s
  over 16 spots in 4 patterns.
- Online: the host picks and sends the attacks.

## Copy (rough)

Now with `room(player) == room` for its wait and `hard_mode` for its speed, pause and regrowth. Its souls, pillars,
partner heads and room measurement are not in the language.

**Full behaviour (2026-12-03):** a clone with "Its base's own AI" (or "plus mine") runs all of its own code. The clone
engine links its partners anywhere in the level, or lets it fight alone: `FUMA_TRIO_LINK.md`. The AI copy (the script) is
only for "Only my AI".

## New shots

- Type 0, id 88 (its souls and pillars, through PushEffect 0x89216518), from the Fuma DLC's shot DLLs (not yet
  matched to a file by name). In the script as `# shoot "oxocutioner soul"` / `# shoot "oxocutioner pillar"`.
- Type 0, id 89: the absorb sparkles (shared with Chimyriad's shots).
