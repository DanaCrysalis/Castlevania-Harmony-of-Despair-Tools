# The Sea Demon (`sedm`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_sedm.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4E30: vt+0x4C 0x82360488, vt+0x58 0x8234E7A0, vt+0x68 0x8234D5F0, vt+0x6C 0x8234D9F0, vt+0x88
  0x8235FDF8, vt+0xB0 0x82351778.
- Think 0x8234E1B0: calls the handler in +0xF430 with dt. Activation 0x8234D5A0: hover time +0xF3D0 = 3.0, **1.5 when
  `sub_82223348()+0xFC4`** (Hard).

## Handlers
- 0x8234EFC0 start, 0x8234F300 / 0x8234F460 wait, 0x8234F170 decide, 0x8234F568 appear (fade-in, **sound 215**).
- 0x8234F7C0 hover: anim 0, limit 200.0, spot (-side x RANDF(55, 85), RANDF(-85, -55)), gains 5.0 / 2.0 through
  the shared steer `sub_8234ECB0` (frdm / thdm too), 30 px. The steer's exact form [inferred]: a = k1 x offset - k2 x
  v, as the Imp's.
- 0x82351028 pick: random % 5 < 2 dive, else strike.
- Dive 0x8234FA68 / 0x8234FD68 / 0x8234FEA0 / 0x82350100: RANDF(-115, -85), 40.0, 10.0, anim 1, **sound 209**, 600.0.
- Strike 0x823503F0..0x82350AC0: RANDF(70, 115), RANDF(-130, -70), 15.0; steps 0.4, 0.5, 0.3, then to 1.0.
- 0x823510F8 wing flaps (**sound 208**); 0x82350C18 / 0x82350EC0 death (sounds 214, 69).

## Proxy needs
The strike as `attack own 1` (its jointed body's moves): handler +0xF430 = 0x823503F0, it runs 0x82350688,
0x823507E8, 0x82350958, 0x82350AC0 and returns to 0x8234F7C0 (hover). Not added (its parts' damage not traced).
