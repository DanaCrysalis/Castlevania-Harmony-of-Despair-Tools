# R. Skele-Dragon (`DLL_FCwhitedra`), its own AI decoded (2026-11-29)

Image base 0x88600000. [seen] unless marked; from the existing decoding, rechecked at the addresses below. Used by
`tools/hodlib/ai_originals/dlc_DLL_FCwhitedra.json`.

## States (think 0x88611B38, +17600)
- Hit flag +17618 (OnDamaged), death flag +17619.
- Sight 0x88612240: +545 == +544 (same room), +17612 (side) * dx > 0 (in front), |dx| < 208, |dy| < 176.
- **0 idle**: sight or hit -> 1.
- **1 extend** 0x88611CA0: neck reach +17632 = side * 44 * t / 1.0 (/ 0.5 when `vt+0x40`, s16, Hard).
- **2 attack** 0x88611DA8: a head target dy + RandFloat(-48, -16) every 0.5 s (0.3), head +17636 moves 50 px/s
  (100); a shot on head frame 1 every second cycle (+17772; every cycle on Hard); 5 s without sight (+17776) -> 3.
- **3 sway** 0x88611FE0: random heights around its own; sight or hit -> 2.
- **4 dying** 0x88612150: its own (the neck pieces' death pictures).
- Shot 0x886127A0: ShotReq type 8 id 23 ("fireball") via PushEffect 0x88613C70, direction player - mouth, no
  speed; Hard adds +-0.5236 rad (three requests). dllshotFCfireball ignores the direction.

## Sounds
None of its own.
