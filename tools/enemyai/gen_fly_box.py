"""Make enemyclone.FLY_BOX: the body box the AI engine asks the game for when a flying base gets "walls on".

  python tools/enemyai/gen_fly_box.py           print the table (paste it into tools/hodlib/enemyclone.py)
  python tools/enemyai/gen_fly_box.py --check   exit 1 when enemyclone.FLY_BOX differs from what the DLC data gives

For each base the engine may need a box for (enemyclone.flies_alone(base, "replace")), from its own sprite folder
(customenemies.BASES, first folder, first .opd): the first key frame (animation 0 first, then the others) that has a
hitbox. All values are px from the sprite pivot, y down:
- l, r, t: hitbox 0 of that frame (x - ox, + w; y - oy). The box is made symmetric about the pivot (the game makes the
  feet and wall points symmetric anyway): half-width ceil((r - l) / 2), at most 25 (the game's limit).
- b: the frame's lowest visible row + 2 (the bat: lowest visible row 7, b = 9), counted here as its "visible bottom"
  (the row just below that lowest pixel with alpha > 0) + 1 (from
  sprites.Sprite.render; the parts' tile rectangles have transparent padding). The game stands the feet points on
  b - 1, so the sprite rests on the floor, as the walkers' own boxes do (hitbox bottom 0 at the feet, b = 1).
  Checked in the game on 2026-11-13 with the bat: it stands on the floor. The other boxes are not checked yet.
HAND_FRAMES gives the frames to use where the first frame is not the base's body (l, t, r by hand, b from the
visible bottom of those frames). HAND gives whole boxes that come from elsewhere. A base without local data, or
whose folder is another base's (R. Altair uses the Fleaman's), is left out: enemyclone.fly_box() gives (-8, -8, 8, 8).
The game freezes a box that starts with a point 16 px or more inside a solid, so the engine checks the head, the feet
and the wall points before it asks for the box, and holds the enemy still meanwhile (not a base that moves itself in
its own code beside the AI). Known limit: "walls on" inside a space tighter than the box (a corridor lower than the
box, beside a pillar thinner than the box) can still leave it stuck until the AI says "walls off": turn walls on in
the open. docs/research/ENEMY_AI.md (Box requests) has the game's rules for the rectangle and the engine's box check.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from hodlib import customenemies, enemyclone, library, sprites  # noqa: E402

MAX_HALF = 25
# base: (l, t, r, frames): b = the lowest visible bottom of these frames + 1
HAND_FRAMES = {
    "DLL_FCbat": (-8, -6, 8, (1, 2, 3)),          # its flying frames 1-3 (animation 1): visible bottom 8 (frame 0
                                                  # is the bat hanging from the ceiling)
    "DLL_FcDracula": (-10, -60, 10, (5,)),        # frame 5, his standing body (animation 5; frame 0's box is a small
                                                  # one at his feet) [check in game]
    "DLL_PsBeel": (-20, -47, 20, (0,)),           # frame 0 (animation 0, what a clone shows first): its body without
                                                  # the arm reaching right [check in game]
    "DLL_FCwhitedra": (-15, -5, 15, (0,)),        # frame 0: a head on a wall: its pivot is at the wall, the box
                                                  # covers the whole head
    "DLL_Region": (-24, -24, 24, (0,)),           # frame 0, the whole ball (animation 0 starts on a small core frame)
}
# base: (l, t, r, b) by hand
HAND = {
    "DLL_FCfishman": (-6, -30, 6, 1),     # what its own think sends (the zombie's rule: t + 1, b + 1)
}


def visible_bottom(spr, frame):
    """The row just below the lowest visible pixel (alpha > 0) of `frame`, from the pivot; None when nothing shows."""
    img, (_, y0) = spr.render(frame)
    rows = np.where((img[..., 3] > 0).any(axis=1))[0]
    return int(rows[-1]) + 1 + y0 if len(rows) else None


def _first_box(spr):
    opd = spr.opd
    for a in opd.anims:
        for frame, _ in a.keys:
            fr = opd.frames[frame] if frame < len(opd.frames) else None
            if fr and fr.hitboxes:
                x, y, w, h = fr.hitboxes[0]
                vis = visible_bottom(spr, fr)
                bottom = vis + 1 if vis is not None else y - fr.oy + h   # (nothing visible: the hitbox bottom)
                return x - fr.ox, y - fr.oy, x - fr.ox + w, bottom
    return None


def generate():
    """{base: (l, t, r, b)} from the installed official DLC (deterministic: sorted, integer arithmetic)."""
    folders = {library.package_number(f): f for f in library.official_folders()}
    first = {}
    for b, (_, fl) in customenemies.BASES.items():
        first.setdefault(fl[0], []).append(b)
    out = {}
    for base in sorted(enemyclone.THINK):
        if not enemyclone.flies_alone(base, "replace") or base not in customenemies.BASES:
            continue
        if base in HAND:
            out[base] = HAND[base]
            continue
        pkg, fl = customenemies.BASES[base]
        d = os.path.join(folders.get(pkg, ""), "data", "enemy", fl[0])
        if len(first[fl[0]]) > 1 or not os.path.isdir(d):
            continue
        opds = sorted(f for f in os.listdir(d) if f.lower().endswith(".opd"))
        if not opds:
            continue
        spr = sprites.Sprite(os.path.join(d, opds[0]))
        if base in HAND_FRAMES:
            l, t, r, frames = HAND_FRAMES[base]
            vis = [visible_bottom(spr, f) for f in frames if f < len(spr.opd.frames)]
            vis = [v for v in vis if v is not None]
            if vis:
                out[base] = (l, t, r, max(vis) + 1)
            continue
        box = _first_box(spr)
        if not box:
            continue
        l, t, r, b = box
        hw = min(MAX_HALF, max(1, -((l - r) // 2)))   # (ceil((r - l) / 2))
        if t >= b:
            continue
        out[base] = (-hw, t, hw, b)
    return out


def table_text(boxes):
    items = ['"%s": (%d, %d, %d, %d)' % ((k,) + tuple(v)) for k, v in sorted(boxes.items())]
    lines, cur = [], "    "
    for it in items:
        if len(cur) + len(it) + 2 > 118:
            lines.append(cur.rstrip())
            cur = "    "
        cur += it + ", "
    lines.append(cur.rstrip())
    return "FLY_BOX = {\n" + "\n".join(lines) + "\n}"


if __name__ == "__main__":
    boxes = generate()
    if "--check" in sys.argv:
        same = boxes == enemyclone.FLY_BOX
        print("enemyclone.FLY_BOX matches the DLC data" if same
              else "enemyclone.FLY_BOX differs:\n" + table_text(boxes))
        sys.exit(0 if same else 1)
    print(table_text(boxes))
