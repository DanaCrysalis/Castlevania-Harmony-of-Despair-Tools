# The Mimic (`mimi00`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_mimi00.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4748: vt+0x40 0x82336590 (message 0x209 -> +0xF3B0 = 1, the wake flag), vt+0x68 0x82335978, vt+0x84
  none, vt+0x88 0x823364A0 (death: animation 4, **sound 206**, fade).
- Think 0x82335AB0, state +0xF3A4 (0-7, switch 0x82335B84). Preamble: when the body sprite's current key is 0x12
  (`sub_823D4098`), **sound 205** once (+0xF3B1 latch), cleared on any other key.

## States (from the earlier read, the numbers checked)
- 0: waits for +0xF3B0, shows its body (vt+0x20 1), state 1. 1: animation 1 loop, state 2. 2: at the cycle end
  (+0x4A) faces (`sub_82336A30`), near box `sub_823368B0` (200 x 150) -> lunge (anim 3) else walk (anim 2).
- 3 walk: +120 px/s each second to 60; own check `sub_823365C0` (16 px sweep, ledge probe) -> brake. 5 lunge: +300
  to 250 (0x821C4440); target 40 px behind -> brake. 6 brake: -400 (0x821EB7E0) to 0. 4 recover: cycle end, faces,
  clear -> lunge within 400 px, else walk. Airborne add 300 px/s each second.

## Proxy needs / New shots
None (touch only). The wake message's sender was not traced.
