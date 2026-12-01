"""Slot 9 (Wrexxial v0.6.0): owed base-game AI items. python run_slot9.py GROUP TAG [SECS]
Groups (one level each, built from test_level_bosses: floor top row 46, y 735; player at col 58 unless said):
  a154   Axe Knight mode 1 `every 0.5: anim 0`, near the player              (154)
  a155   Axe Knight mode 1 `every 0.25: anim 0` + `every 0.5: anim 3`, near   (155)
  a156   Frozen Shade mode 1 `every 0.5: anim 0`, near                        (156)
  a157n  Nova Skeleton mode 1 `every 0.5: anim 0`, near                       (157)
  a157s  Amalaric Sniper mode 1 `every 0.5: anim 0`, near                     (157)
  a158   Malachi mode 1 `every 0.5: anim 0`, near                             (158)
  a161ax Axe Knight mode 1 `every 2: jump 48`, near (jumps while approaching) (161, Axe Knight part)
  pens   penned, no player needed: 159 (Skeleton mode 2 every 0.2 anim 0), 166 (Skeleton + Axe Knight mode 2
         attack 1 then anim 1), 160 (Dead Warrior / Moldy Corpse walls off + gravity off; Dead Warrior + move stop),
         161 (Dead Warrior / Moldy Corpse mode 1 jump 48), 165 (Moldy Corpse walls off gravity on jump 48)
  p129   penned, mode 1 `every 3: attack own`: Skeleton Gunman, Nova Skeleton, Man-eating Plant (129)
Memory: gt.run (base clones' state, anim and position each frame; RAW extras below); frames for the attacks."""
import sys

import gt

GROUP, TAG = sys.argv[1], sys.argv[2]
SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 40
gt.RAW = True
gt.EXTRA_OFFS[:] = [0xF3A4, 0xF3A8, 0xF3AC, 0xF3B0, 0xF3B8, 0xF3B9, 0xF3BC, 0xF3D4, 0xF3EA, 0xF3BD, 0xF444, 0xF448, 0xF494, 0xF3F5, 0xF408]

A05 = "state a:\n    every 0.5:\n        anim 0\n"
NEAR = {
    "a154": [("axe_am", A05, "extend", False)],
    "a155": [("axe_am", "state a:\n    every 0.25:\n        anim 0\n    every 0.5:\n        anim 3\n", "extend", False)],
    "a156": [("oferia", A05, "extend", True)],
    "a156b": [("oferia", A05, "extend", "close")],
    "a157n": [("YA_SK7", A05, "extend", False)],
    "a157s": [("amala", A05, "extend", False)],
    "a158": [("evil", A05, "extend", False)],
    "a161ax": [("axe_am", "state a:\n    every 2:\n        jump 48\n", "extend", False)],
}
PENS = {
    "pens": [
        ("ya_skl", "state a:\n    every 0.2:\n        anim 0\n", "replace"),                          # 159
        ("ya_skl", "state a:\n    attack 1\n    anim 1\n    wait 3\n    anim 1\n    wait 3\n", "replace"),   # 166
        ("axe_am", "state a:\n    attack 1\n    anim 1\n    wait 3\n    anim 1\n    wait 3\n", "replace"),   # 166
        ("halfh", "state a:\n    walls off\n    gravity off\n", "extend"),                               # 160
        ("matan0", "state a:\n    walls off\n    gravity off\n", "extend"),                              # 160
        ("halfh", "state a:\n    walls off\n    gravity off\n    move stop\n", "extend"),                # 160
        ("halfh", "state a:\n    every 3:\n        jump 48\n", "extend"),                                # 161
        ("matan0", "state a:\n    every 3:\n        jump 48\n", "extend"),                               # 161
        ("matan0", "state a:\n    walls off\n    gravity on\n    every 3:\n        jump 48\n", "extend"),  # 165
    ],
    "p129": [
        ("fu_sg", "state a:\n    every 3:\n        attack own\n", "extend"),
        ("YA_SK7", "state a:\n    every 3:\n        attack own\n", "extend"),
        ("syoku", "state a:\n    every 3:\n        attack own\n", "extend"),
    ],
}

L = gt.Level("zz_test_slot9_" + GROUP)
if GROUP in NEAR:
    base, sc, mode, fly = NEAR[GROUP][0]
    L.clone("tz0", base, sc, mode=mode)
    if fly == "close":
        L.enemy("@tz0", (58 + 5) * 16, 700, right=False)   # ~80 px right, at the player's height
    else:
        L.enemy("@tz0", (58 + 9) * 16, 600 if fly else 735, right=False)   # ~140 px right of the player, facing it
    p = L.build(players_x=58 * 16)
    rows, log = gt.run(TAG, p, secs=SECS, follow="all", frames_every=1)
else:
    cols = [2, 12, 22, 32, 42, 64, 74, 84, 94, 104]
    for i, (base, sc, mode) in enumerate(PENS[GROUP]):
        a = cols[i]
        L.rect(a, 26, a, 45); L.rect(a + 9, 26, a + 9, 45)
        L.clone("tz%d" % i, base, sc, mode=mode)
        L.enemy("@tz%d" % i, (a + 5) * 16, 735, right=True)
    p = L.build(players_x=58 * 16)
    rows, log = gt.run(TAG, p, secs=SECS, follow="all", frames_every=1)
print("\n".join(l for l in gt.ai_lines(log)))
