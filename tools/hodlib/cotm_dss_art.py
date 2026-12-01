"""Nathan's DSS art (fire whips, the ten elemental whips, Card Swap cards, Uranus summons, Salamander and every other
DSS combination) from the player's own Castlevania: Circle of the Moon (USA) ROM, on top of his D5 body.

A clean port of DanaCrysalis's Nathan DSS asset chain (CVHDmods, ported with permission), read from its source and
never run. nathan_firewhip_assets.build() drives it, in this order (mods/nathan/tools/):
  1. the fire-whip, fire-spin and cast overlays           nathan_firewhip_assets.py:28-129
  2. the Mercury rows (ten elements x three poses)          nathan_mercury_assets.append
  3. Card Swap prepare                                      nathan_card_swap_assets.prepare
  4. Uranus prepare (the summon traces)                     nathan_uranus_assets.prepare
  5. Salamander prepare                                     nathan_salamander_assets.prepare
  6. all-DSS prepare (big-bone turns: Pillow rotate)        nathan_all_dss_assets.prepare
  7. one pack() of every image into 128x128 pages           core/tools/sheet2hod.py pack (cotm_nathan.pack)
  8. gold/white blends, Card Swap and Uranus append         nathan_firewhip_assets.py:153-167
  9. palette layers                                         nathan_palette_layers.split (kBodyEffects, kBodyTintable)
 10. Salamander and all-DSS append, costume rows 96-191, the one-pixel foot-line lift, the body OPD/COL/CSR; the
     invisible weapon sprites (Simon's p_wpaa/ab/ac stripped as nathan_whip.py does, fitted by
     nathan_whip_hitboxes.main and nathan_spin_weapon.main, then nathan_mercury_assets.weapons and the blank
     animation) and the weapon COL (nathan_all_dss_assets.weapon_palettes).
Dana's C++ headers are given as text in the report (his nathan_dss_assets.h, nathan_card_swap_assets.h,
nathan_uranus_assets.h, nathan_salamander_assets.h, nathan_all_dss_assets.h), with his report.json and
mercury_assets.json; the preview PNGs he renders are left out (nothing reads them). Every file is byte for byte what
Dana's chain writes, checked by test_cotm_dss_art.py against a transcription of it.

Inputs (all the player's own):
  rom        the USA ROM (bytes, an opened dumps.GbaRom, or a cotm_nathan.Library made from it)
  read(rel)  Simon (8-bit)'s package data/ folder (as cotm_nathan.body_sprite; also opd/weapon/wp/p_wpaa..ac)
  game_read(rel)  the base game's data/ folder (opd/skill/uy/p_uy00..02: the Item Crash art Dana reuses)
  dive_kick  Dana's two hand-made dive kick poses (as cotm_nathan.body_sprite)
  traces     {attribute: trace} of cotm_trace.all_traces (made from the ROM when not given)
Pillow (9.1 or newer: Image.Resampling) is needed for three of Dana's steps that use it (Uranus nearest-neighbour
scaling and its bounding boxes, the big-bone rotations); the rest is the standard library. Those three follow the
installed Pillow, as Dana's chain does; the byte match was proven on Pillow 13.0.0.

Where the inputs come from, as Dana's chain:
  the summon config  SUMMON_VISUALS is mods/nathan/config/nathan_summon_visuals.json, the copy Dana's release ships.
                     His nathan_uranus_assets reads WORK/nathan_summon_visuals.json, which no CVHDmods tool writes, so
                     the repo config is the one any real build has.
  weapon sprites     p_wpf0..2.opd are the bytes of Dana's FIRST build. His rebuilds start from the installed
                     p_wpf0..2 and keep their stale frames; the game plays both the same (the sprites are invisible and
                     only their hitbox steps are read).
cn.pack refuses a zero-size image, which Dana's packer would place on a shelf; no real input makes one.

report["proxy"] holds every value of Dana's generated headers under his names (kBaseFrames .. kAllBounds, the 28
pose lists as [frame, ticks], kSummonCores as [frame, x, y, sx, sy], SalamanderBody as its frame list), so the HoD
proxy's data file can be written from the report alone, plus the older keys (fire_palette, summon, frames, ...).
The rules for reading them live in Dana's runtime, not here: kAllFx is indexed [resource - 10] and kAllBody
[resource - 94]; kSummonCores sx/sy are an inverse scale (256 = 1x, drawn at 256/sx), and a core is drawn only if
frame && sx && sy; kBlackDogAuraBounds holds the raw bounds: the runtime takes 1 off top and bottom once, then also
clamps them to the view (nathan_dss_damage.cpp:69-71); kAllMarsSlots is read as kAllMarsSlots[a < 10 ? a : 0].
"""
import hashlib

from . import cotm_nathan as cn
from . import sotn_sprites as ss
from .cotm_nathan import _crop, _flip_x, _flip_y

__all__ = ["CotmDssError", "build", "BODY_FOLDER", "WEAPON_FOLDER", "SUMMON_VISUALS", "MERCURY_BODIES",
           "MERCURY_SCRIPTS"]


class CotmDssError(ValueError):
    pass


def _need(cond, what):
    if not cond:
        raise CotmDssError(what)


BODY_FOLDER = "data/opd/player/nathan/"
WEAPON_FOLDER = "data/opd/weapon/wp/"
BASE = 0x08000000
NONE = 0xFFFFFFFF
FOOT_LINE_SHIFT = -1
CAST_SLOT = 35
GOLD_PALETTE, WHITE_PALETTE, COSTUME_PALETTE = 16, 80, 96
GOLD_LEVELS, WHITE_LEVELS = 64, 16
NATIVE_GOLD = 0x456524
STAND_SCRIPT, CROUCH_SCRIPT = 0x479430, 0x479498
COSTUME_RGB = ((13, 20, 15), (0, 0, 0), (248, 248, 248), (57, 130, 8), (57, 123, 85), (48, 50, 99), (24, 26, 72),
               (189, 206, 196), (184, 207, 216), (121, 136, 156), (81, 98, 123), (48, 50, 99), (255, 99, 226),
               (173, 90, 168), (156, 33, 135), (113, 156, 149))
ELEMENTS = ('Salamander', 'Serpent', 'Mandragora', 'Golem', 'Cockatrice', 'Manticore', 'Griffin', 'Thunderbird',
            'Unicorn', 'Black Dog')
MERCURY_BODIES = (54, 57, 60, 66, 63, 78, 69, 72, 75, 81)
MERCURY_SCRIPTS = ((0x479430, 0x479498, 0x479464), (0x47bed4, 0x47bf24, 0x47befc), (0x47f554, 0x47f520, 0x47f588),
                   (0x482d0c, 0x482d50, 0x482cb0), (0x4863bc, 0x48643c, 0x4863fc), (0x489b1c, 0x489b58, 0x489ae0),
                   (0x48eb58, 0x48ebf8, 0x48eba8), (0x4923d4, 0x49243c, 0x492408), (0x495f98, 0x495ff8, 0x495fc8),
                   (0x4995e8, 0x499658, 0x499620))
# Dana's mods/nathan/config/nathan_summon_visuals.json (the values the build reads)
SUMMON_VISUALS = {"tick_hz": 59.72750057, "timeline_ticks": 448, "visual_clip": (-160, -180, 160, 12),
                  "cores": (9, 10, 72, 12, 8, 1, 8, 4, 4, 11), "opacity": 0.75, "cast_entrance_ticks": 54,
                  "reference": "https://www.youtube.com/watch?v=V5c8smOx61A"}
WEAPONS = (("f0", "aa"), ("f1", "ab"), ("f2", "ac"))          # Nathan's weapon sprite <- Simon's (nathan_whip.py)
WEAPON_PAGE, WEAPON_COL = "f_wpf0.csr", "c_wpf0.col"
CRASH_ART = (('CrashKnife', 'uy00', [15]), ('CrashAxe', 'uy00', [4]), ('CrashCross', 'uy00', [0, 2]),
             ('CrashBible', 'uy00', [13, 14]), ('CrashJavelin', 'uy00', [18]), ('CrashHoly', 'uy01', list(range(2, 14))),
             ('CrashRock', 'uy02', [4]))
WIND_SLASHES = [[[82, 84, 86, 88], [89, 90, 93, 95], [97, 99, 103, 103], [105, 108, 113, 113]],
                [[115, 117, 119, 121], [122, 123, 125, 127], [129, 131, 135, 135], [137, 140, 145, 145]],
                [[147, 148, 150, 152], [154, 155, 156, 158], [160, 162, 164, 168], [170, 173, 178, 180]]]


# ------------------------------------------------------------------------------------------------ sprite model

class Part:
    __slots__ = ("x", "y", "page", "gx", "gy", "w", "h", "flags", "tail")

    def __init__(self, x, y, page, gx, gy, w, h, flags, tail=bytes(6)):
        self.x, self.y, self.page, self.gx, self.gy, self.w, self.h, self.flags, self.tail = \
            x, y, page, gx, gy, w, h, flags, tail

    def copy(self):
        return Part(self.x, self.y, self.page, self.gx, self.gy, self.w, self.h, self.flags, self.tail)


class Frame:
    __slots__ = ("head", "boxes", "parts")

    def __init__(self, head, boxes, parts):
        self.head, self.boxes, self.parts = head, boxes, parts

    def copy(self):
        return Frame(self.head, list(self.boxes), [p.copy() for p in self.parts])


class Anim:
    __slots__ = ("head", "steps")

    def __init__(self, head, steps):
        self.head, self.steps = head, steps

    def copy(self):
        return Anim(self.head, [list(s) for s in self.steps])

    def labelled(self, label):
        h = bytearray(self.head)
        h[0] = len(label)
        h[1:16] = label.ljust(15, b"\0")
        self.head = bytes(h)


class Sprite:
    """An OPD as Dana's hodsprite holds it: the OpdDoc (sections, page entries, palette name) and its frames/anims."""

    def __init__(self, data, what):
        try:
            self.doc = ss.OpdDoc(data)
        except ss.SotnSpriteError as e:
            raise CotmDssError("%s: %s" % (what, e)) from None
        self.frames = []
        for i, rec in enumerate(self.doc.frames):
            nh = int.from_bytes(rec[39:41], "big")
            boxes = [tuple(int.from_bytes(rec[45 + 8 * k + 2 * j:47 + 8 * k + 2 * j], "big", signed=True)
                           for j in range(4)) for k in range(nh)]
            at = 45 + 8 * nh
            parts = [Part(*p, tail=rec[at + 22 * k + 16:at + 22 * k + 22]) for k, p in enumerate(self.doc.frame_parts(i))]
            self.frames.append(Frame(rec[:45], boxes, parts))
        self.anims = [Anim(rec[:39], [list(s) for s in ss.anim_steps(rec)]) for rec in self.doc.anims]

    def copy(self):
        out = object.__new__(Sprite)
        out.doc = self.doc
        out.frames = [f.copy() for f in self.frames]
        out.anims = [a.copy() for a in self.anims]
        return out

    def to_bytes(self, what):
        for i, a in enumerate(self.anims):
            for fi, _, tail in a.steps:
                _need(fi < len(self.frames) and len(tail) == 17, "%s: animation %d uses frame %d" % (what, i, fi))
        # (Dana asserts fewer than 65535 frames: nathan_firewhip_assets.py:217)
        _need(len(self.frames) < 65535 and len(self.anims) < 65536, "%s: too many frames" % what)
        try:
            self.doc.frames = [ss.frame_record(f.head, f.boxes, [(p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags,
                                                                  p.tail) for p in f.parts]) for f in self.frames]
            self.doc.anims = [ss.anim_record(a.head, [tuple(s) for s in a.steps]) for a in self.anims]
        except Exception as e:  # noqa: BLE001  (struct.error: a value outside its field)
            raise CotmDssError("%s: a value does not fit the sprite file (%s)" % (what, e)) from None
        return self.doc.to_bytes()


def _read(read, rel):
    try:
        b = read(rel)
    except (OSError, KeyError, ss.SotnSpriteError) as e:
        raise CotmDssError("%s: %s" % (rel, e)) from None
    _need(isinstance(b, (bytes, bytearray)), "%s: not read" % rel)
    return bytes(b)


def _page(data, what):
    """(w, h, pixels) of a .csr (4- or 8-bit, as Dana's read_csr)."""
    _need(len(data) >= ss.CSR_HEADER, "%s: short page" % what)
    w, h = int.from_bytes(data[0x20:0x22], "big"), int.from_bytes(data[0x22:0x24], "big")
    if data[0x24] == 1:
        px = data[ss.CSR_HEADER:ss.CSR_HEADER + w * h]
    else:
        px = bytearray()
        for b in data[ss.CSR_HEADER:ss.CSR_HEADER + w * h // 2]:
            px += bytes((b >> 4, b & 15))
    _need(len(px) == w * h, "%s: short page" % what)
    return w, h, bytes(px)


def _col(data, what):
    """(header, 256 palettes of 16 (r, g, b, pad)) as Dana's read_col."""
    _need(len(data) >= 0x20 + 4096 * 4, "%s: short palette file" % what)
    cols = [(data[0x22 + 4 * i], data[0x21 + 4 * i], data[0x20 + 4 * i], data[0x23 + 4 * i]) for i in range(4096)]
    return data[:0x20], [cols[16 * p:16 * p + 16] for p in range(256)]


def _col_bytes(header, palettes, what):
    try:
        return ss.col_bytes(header, [[c[2], c[1], c[0], c[3] if len(c) > 3 else 0] for pal in palettes for c in pal])
    except ss.SotnSpriteError as e:
        raise CotmDssError("%s: %s" % (what, e)) from None


def _rgb5(rom, off):
    _need(0 <= off and off + 32 <= len(rom), "palette out of range at 0x%X" % off)
    return [(v & 31, (v >> 5) & 31, (v >> 10) & 31, 0) for v in
            (int.from_bytes(rom[off + 2 * i:off + 2 * i + 2], "little") for i in range(16))]


def _script(rom, address, what, flips=False):
    """[(word, frame)] of a CotM script up to its control word; a step must be under 4095 ticks (no flips)."""
    out = []
    for _ in range(4096):
        _need(0 <= address and address + 4 <= len(rom), "%s: script out of range" % what)
        word, number = int.from_bytes(rom[address:address + 2], "little"), \
            int.from_bytes(rom[address + 2:address + 4], "little")
        address += 4
        if word & 0x8000:
            return out
        _need(0 < word & 0x1FFF < 4095 if flips else word < 4095, "%s: script step 0x%X" % (what, word))
        out.append((word, number))
    raise CotmDssError("%s: unterminated script" % what)


def _chunk_image(c):
    """A part's indexed pixels with its own flips (the PNG Dana opens, transposed)."""
    im = (c.w, c.h, c.pixels)
    if c.flags & 0x10:
        im = _flip_x(im)
    if c.flags & 0x20:
        im = _flip_y(im)
    return im


def _placed(c, fx, fy):
    """(x, y, image) of a part with the step's flips, as every Dana tool places one."""
    im, x, y = _chunk_image(c), c.x, c.y
    if fx:
        im = _flip_x(im)
        x = -x - im[0]
    if fy:
        im = _flip_y(im)
        y = -y - im[1]
    return x, y, im


def _find(palettes, colors):
    return next((i for i, p in enumerate(palettes) if p == colors), None)


def _pil():
    try:
        from PIL import Image
    except ImportError:
        raise CotmDssError("Pillow is needed for the Uranus summons and the big-bone turns (Dana's tools scale and "
                           "rotate those with it): pip install pillow") from None
    if not hasattr(Image, "Resampling"):
        raise CotmDssError("Pillow 9.1 or newer is needed (Image.Resampling) for the Uranus summons and the big-bone "
                           "turns: pip install --upgrade pillow")
    return Image


def _part_pixels(page_of, p, what):
    """A part's indexed pixels, row by row, read from its page; a part outside its page is refused."""
    w, px = page_of(p.page)
    h = len(px) // w if w > 0 else 0
    _need(0 <= p.w and 0 <= p.h, "%s: a part with a negative size" % what)
    _need(0 <= p.gx and 0 <= p.gy and p.gx + p.w <= w and p.gy + p.h <= h, "%s: a part outside its page" % what)
    return b"".join(bytes(px[(p.gy + y) * w + p.gx:(p.gy + y) * w + p.gx + p.w]) for y in range(p.h))


def _pack(sizes):
    """cn.pack (sheet2hod.pack) of the images. A zero-size image is refused (Dana's packer would place it on a shelf;
    no real input makes one)."""
    _need(all(w > 0 and h > 0 for w, h in sizes), "an empty (zero-size) image cannot be packed")
    try:
        return cn.pack(sizes)
    except cn.CotmNathanError as e:
        raise CotmDssError(str(e)) from None


def _csr(header, px, what):
    """A 128x128 4-bit page; a pixel index above 15 is refused as Dana's write_csr does."""
    _need(max(px, default=0) <= 15, "%s: a pixel index above 15 on a 4-bit page" % what)
    try:
        return ss.csr_bytes(header, 128, 128, px)
    except ss.SotnSpriteError as e:
        raise CotmDssError("%s: %s" % (what, e)) from None


def _lift(frames, dy):
    """Dana's foot-line lift: every drawn part moved once (a part shared by two frames is not moved twice)."""
    lifted = set()
    for frame in frames:
        for part in frame.parts:
            if id(part) not in lifted:
                lifted.add(id(part))
                part.y += dy


class _Images:
    """Dana's add(): distinct images, keyed by size and pixels."""

    def __init__(self):
        self.images, self.ids = [], {}

    def add(self, im):
        key = (im[0], im[1], bytes(im[2]))
        if key not in self.ids:
            self.ids[key] = len(self.images)
            self.images.append((im[0], im[1], bytes(im[2])))
        return self.ids[key]


def _blend(base, target, levels, level):
    alpha = level * (256 // levels)
    return [tuple((v * (256 - alpha) + t * alpha) >> 8 for v, t in zip(c[:3], target[i])) + (c[3],)
            for i, c in enumerate(base)]


def _pixels(frame, page_of):
    """nathan_whip_hitboxes.pixels: the set of drawn (x, y) of a frame (any non-zero index; part flags unused)."""
    out = set()
    for p in frame.parts:
        tile = _part_pixels(page_of, p, "a whip frame")
        for yy in range(p.h):
            for xx in range(p.w):
                if tile[yy * p.w + xx]:
                    out.add((p.x + xx, p.y + yy))
    return out


def _box(pts):
    """nathan_whip_hitboxes.box (MIN_H 10)."""
    x0 = min(x for x, _ in pts)
    x1 = max(x for x, _ in pts) + 1
    y0 = min(y for _, y in pts)
    y1 = max(y for _, y in pts) + 1
    if y1 - y0 < 10:
        mid = (y0 + y1) // 2
        y0, y1 = mid - 5, mid - 5 + 10
    return (x0, y0, x1 - x0, y1 - y0)


# ------------------------------------------------------------------------------------------------ steps 1-2

def _overlays(lib, rom, sp, original, palettes, page_of, images, pending):
    """Fire whip (31, 32), fire spin (33, 34) and the cast (35). Returns the fire palette row and the cast."""
    fx0 = lib.resource("effects", 0)
    used = max((p.flags >> 8 for f in original.frames for p in f.parts), default=None)
    _need(used is not None, "the D5 body has no parts")
    _need(used < 255, "the D5 body uses palette row %d: no row left after it for the fire palette" % used)
    used += 1
    firepalette = _rgb5(rom, fx0.palette_offset)
    palettes[used] = firepalette

    def native_parts(number):
        if number == 76:
            return []
        _need(number in fx0.frames, "effect 0: frame %d missing" % number)
        return [(c.x, c.y, images.add(_chunk_image(c))) for c in fx0.frames[number]["parts"]]
    stand = [(n, w) for w, n in _script(rom, STAND_SCRIPT, "fire whip")]
    _need(len(stand) >= 2, "fire whip: short script")
    stand = [(stand[1][0], stand[0][1] + stand[1][1])] + stand[2:]
    crouch = [(n, w) for w, n in _script(rom, CROUCH_SCRIPT, "fire crouch")]
    for source_slot, overlay, label in ((16, stand, b'fire whip'), (17, crouch, b'fire crouch')):
        anim = sp.anims[source_slot].copy()
        anim.steps = []
        _need(len(overlay) == len(sp.anims[source_slot].steps), "%s: the script does not match slot %d"
              % (label.decode(), source_slot))
        for (fr, delay, tail), (number, ticks) in zip(sp.anims[source_slot].steps, overlay):
            _need(delay == ticks, "%s: timing differs from slot %d" % (label.decode(), source_slot))
            pending.append((len(sp.frames), native_parts(number), used))
            sp.frames.append(original.frames[fr].copy())
            anim.steps.append([len(sp.frames) - 1, delay, tail])
        anim.labelled(label)
        sp.anims.append(anim)
    candidates = [i for i, (r, g, b, _) in enumerate(firepalette) if i and r >= g >= b and r >= 12]
    candidates.sort(key=lambda i: sum(firepalette[i][:3]))
    _need(candidates, "the fire palette has no flame colour")
    top = len(candidates) - 1
    for source_slot, rest, label in ((28, 0, b'fire spin'), (29, 2, b'fire crouchspin')):
        idle = _pixels(original.frames[original.anims[rest].steps[-1][0]], page_of)
        _need(idle, "slot %d: an empty resting frame" % rest)
        bx0 = min(x for x, y in idle) - 3
        bx1 = max(x for x, y in idle) + 3
        by0 = min(y for x, y in idle) - 3
        anim = original.anims[source_slot].copy()
        anim.steps = []
        for fr, delay, tail in original.anims[source_slot].steps:
            f = original.frames[fr].copy()
            additions = []
            for p in f.parts:
                _need(p.flags & 0xFF == 0, "a body part carries flips")
                tile = _part_pixels(page_of, p, "slot %d" % source_slot)
                out = bytearray(p.w * p.h)
                for y in range(p.h):
                    for x in range(p.w):
                        c = tile[y * p.w + x]
                        if c and (p.x + x < bx0 or p.x + x > bx1 or p.y + y < by0):
                            rgb = palettes[p.flags >> 8][c][:3]
                            out[y * p.w + x] = candidates[min(top, max(0, round(sum(rgb) / 93 * top)))]
                if any(out):
                    additions.append((p.x, p.y, images.add((p.w, p.h, bytes(out)))))
            pending.append((len(sp.frames), additions, used))
            sp.frames.append(f)
            anim.steps.append([len(sp.frames) - 1, delay, tail])
        anim.labelled(label)
        sp.anims.append(anim)
    cast = sp.anims[0].copy()
    cast.steps = []
    for step in cn.source_sequence(lib, {'source': 53}):
        f = original.frames[0].copy()
        f.parts = []
        parts = []
        for c in step['frame']['parts']:
            x, y, im = _placed(c, step['flip_x'], step['flip_y'])
            colors = _rgb5(rom, c.palette_offset)
            pal = _find(palettes, colors)
            if pal is None:
                pal = used + 1
                while any(pal == q for _, _, q in pending):
                    pal += 1
                _need(pal < 256, "no palette row left for the cast")
                palettes[pal] = colors
            parts.append((x, y, images.add(im), pal))
        for x, y, index, pal in parts:
            pending.append((len(sp.frames), [(x, y, index)], pal))
        sp.frames.append(f)
        cast.steps.append([len(sp.frames) - 1, step['delay'], original.anims[0].steps[0][2]])
    sp.anims.append(cast)
    return used, cast


def _mercury(lib, rom, sp, original, palettes, images, pending):
    """nathan_mercury_assets.append -> (slots, report)."""
    slots, report = [[31, 32, 0, 31, 33, 34]], []
    used = {p.flags >> 8 for f in sp.frames for p in f.parts} | {q for _, _, q in pending}

    def palette(offset, body=False):
        colors = _rgb5(rom, offset)
        if body:
            _need(colors == palettes[0], "a Mercury body part is not in Nathan's base palette (0x%X)" % offset)
            return 0
        for i in sorted(used):
            if palettes[i] == colors:
                return i
        i = max(used) + 1
        _need(i < 176, "Mercury: no palette row left")
        palettes[i] = colors
        used.add(i)
        return i

    def parts(frame, fx=False, flipx=False, flipy=False):
        out = []
        for c in frame['parts']:
            x, y, im = _placed(c, flipx, flipy)
            pal = palette(c.palette_offset, body=not fx)
            out.append((x, y, images.add(im), pal))
        return out

    def emit(seq, over, fxres, name, template):
        timeline, t, bseq, eseq = {0}, 0, [], []
        for st in seq:
            bseq.append((t, st))
            t += st['delay']
            timeline.add(t)
        bodytotal, t = t, 0
        for ticks, number in over:
            eseq.append((t, number))
            t += ticks
            timeline.add(t)
        _need(abs(t - bodytotal) <= 1, "%s: effect and body timings differ (%d, %d)" % (name, t, bodytotal))
        total, times = max(t, bodytotal), sorted(timeline)
        tpl = original.anims[template]
        anim = tpl.copy()
        anim.steps = []
        for start, end in zip(times, times[1:]):
            if start >= total:
                break
            st = next(st for at, st in reversed(bseq) if at <= start)
            number = next(n for at, n in reversed(eseq) if at <= start)
            f = original.frames[tpl.steps[0][0]].copy()
            f.parts = []
            art = parts(st['frame'], flipx=st['flip_x'], flipy=st['flip_y'])
            _need(number in fxres.frames, "%s: effect frame %d missing" % (name, number))
            art = parts(fxres.frames[number], fx=True) + art
            for x, y, index, pal in art:
                pending.append((len(sp.frames), [(x, y, index)], pal))
            sp.frames.append(f)
            anim.steps.append([len(sp.frames) - 1, end - start, tpl.steps[0][2]])
        anim.labelled(name.encode()[:15])
        sp.anims.append(anim)
        return len(sp.anims) - 1
    for attr in range(10):
        row = []
        fxres = lib.resource("effects", attr)
        for pose in range(3):
            if attr == 0 and pose < 2:
                row.append(31 + pose)
                continue
            seq = cn.source_sequence(lib, {'source': MERCURY_BODIES[attr] + pose})
            over = _script(rom, MERCURY_SCRIPTS[attr][pose], "%s %d" % (ELEMENTS[attr], pose))
            row.append(emit(seq, over, fxres, ELEMENTS[attr] + ' ' + str(pose), 17 if pose == 1 else 16))
        if attr == 0:
            slots[0][2] = row[2]
            continue
        spins = []
        for pose in range(2):
            anim = sp.anims[row[pose]].copy()
            anim.steps = (anim.steps[5:-2] or anim.steps[-3:]) if attr in (6, 7) else anim.steps[-5:-1]
            sp.anims.append(anim)
            spins.append(len(sp.anims) - 1)
        slots.append([row[0], row[1], row[2], row[0]] + spins)
        report.append({'attribute': ELEMENTS[attr], 'body_resources': [MERCURY_BODIES[attr] + i for i in range(3)],
                       'effect_bank': attr, 'scripts': [hex(a) for a in MERCURY_SCRIPTS[attr]], 'slots': slots[-1]})
    return slots, report


# ------------------------------------------------------------------------------------------------ steps 3-6

def _cards(lib, palettes, images):
    out = []
    for card in cn.card_art(lib):
        palettes[card["palette_row"]] = list(card["palette"])
        out.append((images.add(card["image"]), card["palette_row"]))
    return out


def _trace_actor(actor, i, tick):
    """One actor of summon trace i at a tick -> (bank, frame, sx, sy, angle, id, x, y), whole numbers (a core actor's
    scale is checked by _core_record)."""
    try:
        bank, number, sx, sy = actor['bank'], actor['frame'], actor['sx'], actor['sy']
        angle, ident, ax, ay = actor['angle'], actor['id'], actor['x'], actor['y']
    except (KeyError, TypeError):
        raise CotmDssError("summon trace %d: a malformed actor at tick %d" % (i, tick)) from None
    values = (bank, number, sx, sy, angle, ident, ax, ay)
    _need(all(isinstance(v, int) and not isinstance(v, bool) for v in values),
          "summon trace %d: an actor with a value that is not a whole number at tick %d" % (i, tick))
    return values


def _core_record(i, tick, frame, x, y, sx, sy):
    """A summon core's kSummonCores record (frame, x, y, sx, sy). A negative sx or sy is refused: the proxy data
    file's section 15 writes them as u32 (the other actors are only drawn here, as Dana's chain draws them)."""
    _need(sx >= 0 and sy >= 0, "summon trace %d: a core actor with a negative scale at tick %d" % (i, tick))
    return (frame, x, y, sx, sy)


def _uranus(lib, rom, palettes, images, traces):
    """nathan_uranus_assets.prepare -> spec dict (frames, body, effects, shield, beam, particle/core ticks, aura)."""
    Image = _pil()
    cfg = SUMMON_VISUALS
    count = cfg["timeline_ticks"]
    left, top, right, bottom = cfg["visual_clip"]
    frames, body, effects, allocated, cache = [], [], [], [], {}
    sha1 = hashlib.sha1(rom).hexdigest()

    def allocate(colors):
        pal = next((n for n in range(220, 256) if n not in dict(allocated)), None)
        _need(pal is not None, "Uranus: no palette row left (220-255)")
        palettes[pal] = colors
        allocated.append((pal, colors))
        return pal

    def chunks(key0, frame, dx=0, dy=0, fx=False, fy=False):
        parts = []
        for c in frame['parts']:
            key = key0 + (c.offset, fx, fy, 16)
            if key not in cache:
                x, y, im = _placed(c, fx, fy)
                colors = _rgb5(rom, c.palette_offset)
                pal = _find(palettes, colors)
                if pal is None:
                    pal = allocate(colors)
                cache[key] = (x, y, pal, images.add(im))
            x, y, pal, index = cache[key]
            parts.append((x + round(dx), y + round(dy), index, pal))
        return parts
    for resource in (87, 89, 90):
        sequence = []
        for step in cn.source_sequence(lib, {'source': resource}):
            if step['delay'] >= 4095:
                continue
            frames.append(chunks(("sprites", resource, step['argument']), step['frame'], fx=step['flip_x'],
                                 fy=step['flip_y']))
            sequence.append((len(frames) - 1, step['delay']))
        body.append(sequence)
    particle_ticks, core_ticks = [], []
    lead = cfg["cast_entrance_ticks"]
    for i in range(10):
        trace = traces.get(i) if isinstance(traces, dict) else None
        _need(isinstance(trace, dict) and isinstance(trace.get('frames'), list), "summon trace %d missing" % i)
        _need(trace.get('rom_sha1') == sha1, "Stale summon trace for a different ROM (summon %d)" % i)
        res = lib.resource("effects", 80 + i)
        native = res.frames
        tf = trace['frames']
        _need(all(isinstance(f, list) for f in tf), "summon trace %d: a tick that is not a list of actors" % i)
        _need(len(tf) > 1 and tf[1] and isinstance(tf[1][0], dict) and res.parts_offset + BASE == tf[1][0].get('bank'),
              "summon trace %d: not drawn from effect %d's parts" % (i, 80 + i))
        try:
            identities = {p: j for j, p in enumerate(sorted({x['instance'] for f in tf for x in f}))}
        except (KeyError, TypeError):
            raise CotmDssError("summon trace %d: an actor without an instance" % i) from None
        core_number = cfg["cores"][i]
        _need(core_number in native, "effect %d: core frame %d missing" % (80 + i, core_number))
        core_frame = len(frames)
        frames.append(chunks(("effects", 80 + i, core_number), native[core_number]))
        start, timeline, cores = len(frames), [], []
        for tick in range(count):
            parts, hits, core_record = [], [], (0, 0, 0, 256, 256)
            for actor in tf[tick - lead] if 0 <= tick - lead < len(tf) else []:
                bank, number, sx, sy, angle, ident, ax, ay = _trace_actor(actor, i, tick - lead)
                _need(bank == res.parts_offset + BASE, "summon trace %d: an actor from another bank" % i)
                _need(number in native, "summon trace %d: frame %s missing" % (i, number))
                _need(angle == 0, "summon trace %d: a rotated actor" % i)
                scale_x, scale_y = 256 / max(1, sx), 256 / max(1, sy)
                ax, ay = ax // 65536 - 68, ay // 65536 - 148
                is_core = ident % 2 == 0
                if is_core:
                    core_record = _core_record(i, tick - lead, core_frame, ax, ay, sx, sy)
                drawn, bounds = [], []
                for c in native[number]['parts']:
                    cw, ch, cpx = _chunk_image(c)
                    x0, y0 = round(c.x * scale_x), round(c.y * scale_y)
                    w, h = max(1, round(cw * scale_x)), max(1, round(ch * scale_y))
                    _need(w <= 4096 and h <= 4096, "summon trace %d: an actor scaled past 4096 px" % i)
                    im = Image.frombytes('P', (cw, ch), cpx).resize((w, h), Image.Resampling.NEAREST)
                    colors = _rgb5(rom, c.palette_offset)
                    pal = _find(palettes, colors)
                    if pal is None:
                        pal = allocate(colors)
                    box = im.getbbox()
                    if box:
                        bounds.append((ax + x0 + box[0], ay + y0 + box[1], ax + x0 + box[2], ay + y0 + box[3]))
                    for yy in range(0, 0 if is_core else h, 128):
                        for xx in range(0, w, 128):
                            tile = im.crop((xx, yy, min(w, xx + 128), min(h, yy + 128)))
                            drawn.append((ax + x0 + xx, ay + y0 + yy, images.add(tile.size + (tile.tobytes(),)), pal))
                if not is_core:
                    parts.extend(drawn)
                harmful = i != 8 and (ident % 2 == 1 or i == 9)
                if harmful and bounds:
                    lft = max(left, min(b[0] for b in bounds))
                    tp = max(top, min(b[1] for b in bounds))
                    rt = min(right, max(b[2] for b in bounds))
                    bt = min(bottom, max(b[3] for b in bounds))
                    if lft < rt and tp < bt:
                        hits.append((identities[actor['instance']], lft, tp - 1, rt, bt - 1))
            frames.append(parts)
            timeline.append(hits)
            cores.append(core_record)
        effects.append((start, count))
        particle_ticks.append(timeline)
        core_ticks.append(cores)
    beam = (12, 64, bytes(max(1, 15 - abs(2 * x - 11)) for y in range(64) for x in range(12)))
    colors = [(n * 31 // 15, n * 31 // 15, n * 31 // 15, 0) for n in range(16)]
    pal = _find(palettes, colors)
    if pal is None:
        pal = allocate(colors)
    index = images.add(beam)
    beam_frame = len(frames)
    frames.append([(-6, y, index, pal) for y in (-180, -116, -52)])
    aura, aura_bounds = [], []
    res = lib.resource("effects", 89)
    for number, ticks in ((0, 2), (2, 2), (4, 2), (6, 2), (8, 4), (9, 3), (10, 7)):
        _need(number in res.frames, "effect 89: frame %d missing" % number)
        frames.append(chunks(("effects", 89, number), res.frames[number]))
        aura.append((len(frames) - 1, ticks))
        aura_bounds.append(list(res.frames[number]['bounds']))
    shield = []
    res = lib.resource("effects", 26)
    for number in (0, 3, 7):
        _need(number in res.frames, "effect 26: frame %d missing" % number)
        frames.append(chunks(("effects", 26, number), res.frames[number], dy=-20))
        shield.append(len(frames) - 1)
    return dict(frames=frames, body=body, effects=effects, shield=shield, beam=beam_frame,
                particle_ticks=particle_ticks, core_ticks=core_ticks, aura=aura, aura_bounds=aura_bounds)


def _salamander(lib, rom, palettes, images, summon_frames, game_read):
    """nathan_salamander_assets.prepare -> (frames, seqs, refs)."""
    frames, seqs, refs = [], {}, []
    used = set(range(16, 192)) | set(range(200, 220))
    for parts in summon_frames:
        used.update(p for x, y, i, p in parts)
    used.update(range(16))
    free = list(range(192, 200)) + list(range(220, 256))

    def lookup(colors):
        for p in sorted(used - set(range(16, 192))):
            if palettes[p] == colors:
                return p
        p = next((p for p in free if p not in used), None)
        _need(p is not None, "Salamander: no palette row left")
        palettes[p] = colors
        used.add(p)
        return p

    def palette(offset, body=False):
        colors = _rgb5(rom, offset)
        if body:
            _need(colors == palettes[0], "a Salamander body part is not in Nathan's base palette (0x%X)" % offset)
            return 0
        return lookup(colors)

    def sequence(name, resource, address=None, family='effects'):
        res = lib.resource(family, resource)
        p = res.animation if address is None else address
        _need(p is not None, "%s: resource %d has no script" % (name, resource))
        start, steps = p, []
        for word, n in _script(rom, p, name, flips=True):
            _need(n in res.frames, "%s: frame %d missing" % (name, n))
            out = []
            for c in res.frames[n]['parts']:
                x, y, im = _placed(c, bool(word & 0x2000), bool(word & 0x4000))
                index = images.add(im)
                out.append((x, y, index, palette(c.palette_offset, family == 'sprites')))
            frames.append(out)
            steps.append((len(frames) - 1, word & 0x1FFF))
        seqs[name] = steps
        refs.append(dict(name=name, resource=resource, family=family, script=hex(start),
                         ticks=sum(t for f, t in steps)))
    sequence('JupiterFire', 20)
    sequence('DianaFire', 40)
    sequence('ApolloBomb', 50)
    sequence('ApolloBlast', 50, 0x4d8df4)
    sequence('SaturnBat', 70)
    sequence('SaturnBatAttack', 70, 0x4e25d4)
    sequence('SaturnFire', 70, 0x4e25e8)
    sequence('NeptuneFire', 60)
    sequence('FireImpact', 10)
    sequence('ApolloBody', 24, family='sprites')
    sequence('CrashBody', 86, family='sprites')
    for pose in range(3):
        sequence('MarsBody' + str(pose), 91 + pose, family='sprites')
        sequence('MarsFire' + str(pose), 30, (0x4aad5c, 0x4aadcc, 0x4aad94)[pose])
        _need(sum(t for f, t in seqs['MarsBody' + str(pose)]) == sum(t for f, t in seqs['MarsFire' + str(pose)]),
              "Mars %d: body and fire timings differ" % pose)
    for name, resource, numbers in CRASH_ART:
        rel = "opd/skill/uy/p_%s.opd" % resource
        sp = Sprite(_read(game_read, rel), rel)
        _, colors = _col(_read(game_read, "opd/skill/uy/" + sp.doc.palette), sp.doc.palette)
        names = sp.doc.texture_names()
        pages = {}
        seqs[name] = []
        for n in numbers:
            _need(n < len(sp.frames), "%s: frame %d missing" % (rel, n))
            raw = []
            for part in sp.frames[n].parts:
                _need(part.page < len(names), "%s: a part on a missing page" % rel)
                if part.page not in pages:
                    pages[part.page] = _page(_read(game_read, "opd/skill/uy/" + names[part.page]), names[part.page])
                w, h, px = pages[part.page]
                _need(0 <= part.gx and 0 <= part.gy and part.gx + part.w <= w and part.gy + part.h <= h,
                      "%s: a part outside its page" % rel)
                im = (part.w, part.h, b"".join(px[(part.gy + y) * w + part.gx:(part.gy + y) * w + part.gx + part.w]
                                                for y in range(part.h)))
                _need(not part.flags & 255, "%s: a flipped part" % rel)
                cs = colors[part.flags >> 8]
                if max(v for c in cs for v in c[:3]) > 31:
                    cs = [tuple(round(v * 31 / 255) for v in c[:3]) + (0,) for c in cs]
                raw.append((part.x, part.y, images.add(im), lookup(cs)))
            frames.append(raw)
            seqs[name].append((len(frames) - 1, 4))
        refs.append(dict(name=name, source="assets/data/" + rel, source_frames=numbers, ticks=len(numbers) * 4))
    return frames, seqs, refs


def _all_dss(lib, rom, images):
    """nathan_all_dss_assets.prepare -> (frames, sequences, fx, body, palettes, meta, body_first)."""
    Image = _pil()
    frames, sequences, fx, body, palettes, meta, cache = [], [[]], [], [], [], [], {}

    def emit(family, resource, res, n, flips, isbody):
        key = (family, resource, n, flips, isbody)
        if key in cache:
            return cache[key]
        parts = []
        if n != 65535:
            for c in res.frames[n]['parts']:
                x, y, im = _placed(c, flips & 0x2000, flips & 0x4000)
                cs = _rgb5(rom, c.palette_offset)
                if isbody:
                    pal = 0
                else:
                    if cs not in palettes:
                        palettes.append(cs)
                    pal = palettes.index(cs)
                parts.append((x, y, images.add(im), pal))
        cache[key] = len(frames)
        frames.append(parts)
        return len(frames) - 1

    def resource(family, n, isbody=False):
        res = lib.resource(family, n)
        scripts = []
        p = res.animation
        if p:
            for phase in range(16):
                start, seq, valid = p, [], True
                for step in range(512):
                    _need(0 <= p and p + 4 <= len(rom), "%s %d: script out of range" % (family, n))
                    word, arg = int.from_bytes(rom[p:p + 2], "little"), int.from_bytes(rom[p + 2:p + 4], "little")
                    p += 4
                    if word & 0x8000:
                        if word & 15 not in (0, 1, 2):
                            valid = False
                        break
                    if not 0 < word & 0x1FFF < 4095 or (arg != 65535 and arg not in res.frames):
                        valid = False
                        break
                    seq.append((arg, word & 0x1FFF, word & 0x6000))
                else:
                    valid = False
                if not valid or not seq:
                    break
                scripts.append((start, seq))
        if not scripts:
            scripts = [(None, [(k, 4, 0) for k in res.frames])]
        ids = []
        for start, steps in scripts:
            seq = [(emit(family, n, res, a, f, isbody), t) for a, t, f in steps]
            ids.append(len(sequences))
            sequences.append(seq)
            meta.append(dict(family=family, resource=n, script=start, steps=steps, sequence=ids[-1],
                             timing_verified=start is not None))
        return ids
    for n in range(10, 101):
        fx.append(resource('effects', n))
    res = lib.resource("effects", 99)
    _need(61 in res.frames and len(res.frames[61]['parts']) == 1, "effect 99: the big bone (frame 61) is missing")
    (c,) = res.frames[61]['parts']
    _need((c.w, c.h) == (64, 64) and not c.flags & 48, "effect 99: the big bone is not one plain 64x64 part")
    cs = _rgb5(rom, c.palette_offset)
    if cs not in palettes:
        palettes.append(cs)
    source = Image.frombytes('P', (64, 64), c.pixels)
    seq, rotations = [], [45 * k for k in range(8)]
    for angle in rotations:
        im = source.rotate(-angle, resample=Image.Resampling.NEAREST, fillcolor=0)
        frames.append([(c.x, c.y, images.add(im.size + (im.tobytes(),)), palettes.index(cs))])
        seq.append((len(frames) - 1, 3))
    _need(len(fx[89]) > 5, "effect 99: fewer than six scripts")
    big = fx[89][5]
    sequences[big] = seq
    record = next(m for m in meta if m['sequence'] == big)
    record.update(steps=[(61, 3, 0)] * 8, rotations=rotations, timing_verified=False)
    body_first = len(frames)
    for n in range(94, 128):
        body.append(resource('sprites', n, True))
    _need(len(palettes) <= 256, "all-DSS art: more than 256 palettes")
    return frames, sequences, fx, body, palettes, meta, body_first


# ------------------------------------------------------------------------------------------------ steps 8-10

def _pad16(name, rows):
    """A kAllFx/kAllBody table as its [][16] header writes it: each row padded with its last sequence. An empty row or
    one longer than 16 is refused."""
    _need(all(0 < len(row) <= 16 for row in rows), "%s: a row that is empty or longer than 16" % name)
    return [row + [row[-1]] * (16 - len(row)) for row in rows]


def _split(sp, count, page_of, added, firstpage):
    """nathan_palette_layers.split -> (layers, tintable, mask pages)."""
    imgs, pending, tintable = _Images(), [], []
    for fi in range(count):
        original = sp.frames[fi]
        body = [p for p in original.parts if p.flags >> 8 == 0]
        tintable.append(bool(body))
        if not body:
            continue
        coverage, effects = set(), []
        for p in original.parts:
            _need(p.flags & 255 == 0, "frame %d: a part carries flips" % fi)
            tile = _part_pixels(page_of, p, "frame %d" % fi)
            if p.flags >> 8 == 0:
                coverage.update((p.x + x, p.y + y) for y in range(p.h) for x in range(p.w) if tile[y * p.w + x])
                continue
            tile = bytearray(tile)
            changed = False
            for y in range(p.h):
                for x in range(p.w):
                    if tile[y * p.w + x] and (p.x + x, p.y + y) in coverage:
                        tile[y * p.w + x] = 0
                        changed = True
            if not any(tile):
                continue
            effects.append((p.copy(), imgs.add((p.w, p.h, bytes(tile))) if changed else None))
        original.parts = body
        if effects:
            pending.append((fi, original.copy(), effects))
    positions, npages = _pack([im[:2] for im in imgs.images]) if imgs.images else ([], 0)
    pages = [bytearray(16384) for _ in range(npages)]
    for (w, h, px), (pg, gx, gy) in zip(imgs.images, positions):
        for y in range(h):
            pages[pg][(gy + y) * 128 + gx:(gy + y) * 128 + gx + w] = px[y * w:(y + 1) * w]
    layers = [NONE] * count
    for fi, f, effects in pending:
        f.parts, f.boxes = [], []
        for p, index in effects:
            if index is not None:
                pg, p.gx, p.gy = positions[index]
                p.page = firstpage + len(added) + pg
            f.parts.append(p)
        layers[fi] = len(sp.frames)
        sp.frames.append(f)
    return layers, tintable, pages


def _new_frame(original, parts):
    f = original.frames[0].copy()
    f.parts, f.boxes = parts, []
    return f


def _weapon_sprites(read, body, body_pages, unsplit, unsplit_pages, slots):
    """Nathan's three invisible weapon sprites: nathan_whip.py's copy of Simon's, nathan_whip_hitboxes.main,
    nathan_spin_weapon.main (on the D5 body), nathan_mercury_assets.weapons (on the finished, unsplit body) and the
    blank animation nathan_firewhip_assets adds. -> ({name: bytes}, boxes)."""
    def pixels(sprite, pages, i):
        return _pixels(sprite.frames[i], pages)

    def limits(pts, what):
        _need(pts, "%s: an empty frame" % what)
        return min(x for x, _ in pts), max(x for x, _ in pts), min(y for _, y in pts)
    # nathan_whip_hitboxes.fit
    bx0, bx1, _ = limits(pixels(body, body_pages, body.anims[0].steps[0][0]), "idle")
    per_slot = []
    for slot in (16, 17):
        steps = []
        for fr, delay, _ in body.anims[slot].steps:
            pts = pixels(body, body_pages, fr)
            boxes = []
            for side in ([p for p in pts if p[0] > bx1 + 3], [p for p in pts if p[0] < bx0 - 3]):
                if side and max(x for x, _ in side) - min(x for x, _ in side) + 1 >= 12:
                    boxes.append(_box(side))
            steps.append((delay, boxes))
        per_slot.append(steps)
    # nathan_spin_hitboxes.measure / nathan_spin_weapon
    spins = []
    for weapon_anim, swing_slot, spin_slot, rest in ((0, 16, 28, 0), (1, 17, 29, 2)):
        delays = [st[1] for st in body.anims[spin_slot].steps]
        revolutions = max(60, -(-960 // sum(delays)))
        x0, x1, y0 = limits(pixels(body, body_pages, body.anims[rest].steps[-1][0]), "resting pose")
        x0, x1, y0 = x0 - 3, x1 + 3, y0 - 3
        boxes = []
        for fr, _, _ in body.anims[spin_slot].steps:
            whip = [(x, y) for x, y in pixels(body, body_pages, fr) if x < x0 or x > x1 or y < y0]
            b = []
            if whip:
                wx0, wx1 = min(x for x, _ in whip), max(x for x, _ in whip) + 1
                wy0, wy1 = min(y for _, y in whip), max(y for _, y in whip) + 1
                if wx1 - wx0 < 10:
                    c = (wx0 + wx1) // 2
                    wx0, wx1 = c - 5, c - 5 + 10
                if wy1 - wy0 < 10:
                    c = (wy0 + wy1) // 2
                    wy0, wy1 = c - 5, c - 5 + 10
                b = [(wx0, wy0, wx1 - wx0, wy1 - wy0)]
            boxes.append(b)
        _need(any(boxes), "no whip pixels found in the spin frames")
        spins.append((weapon_anim, swing_slot, delays, revolutions, boxes))
    # nathan_mercury_assets.weapons: boxes from the finished body
    left, right, _ = limits(pixels(unsplit, unsplit_pages, unsplit.anims[0].steps[0][0]), "idle")
    left, right = left - 3, right + 3
    hit = {}
    for row in slots:
        for slot in row:
            for fi, delay, tail in unsplit.anims[slot].steps:
                if fi in hit:
                    continue
                pts = pixels(unsplit, unsplit_pages, fi)
                bs = []
                for side in ([p for p in pts if p[0] > right], [p for p in pts if p[0] < left]):
                    if side and max(x for x, y in side) - min(x for x, y in side) >= 11:
                        if max(y for x, y in side) - min(y for x, y in side) > 24:
                            sx0, sx1 = min(x for x, y in side), max(x for x, y in side)
                            for x in range(sx0, sx1 + 1, 16):
                                segment = [p for p in side if x <= p[0] < x + 16]
                                if segment:
                                    bs.append(_box(segment))
                        else:
                            bs.append(_box(side))
                hit[fi] = bs
    files = {}
    for wid, simon in WEAPONS:
        rel = "opd/weapon/wp/p_wp%s.opd" % simon
        sp = Sprite(_read(read, rel), rel)
        # nathan_whip.py: no art, hitboxes kept, the blank page and palette
        for f in sp.frames:
            f.parts = []
        sp.doc.textures = [ss.texture_entry(WEAPON_PAGE)]
        try:
            sp.doc.palette = WEAPON_COL
        except ss.SotnSpriteError as e:
            raise CotmDssError("%s: %s" % (rel, e)) from None
        _need(sp.frames and sp.anims and sp.anims[0].steps, "%s: no frame or animation" % rel)
        # nathan_whip_hitboxes.main
        frame_t, step_t = sp.frames[0].copy(), list(sp.anims[0].steps[0])
        frame_t.parts = []
        frames = []
        for anim, steps in zip(sp.anims, per_slot):
            anim.steps = []
            for delay, boxes in steps:
                f = frame_t.copy()
                f.boxes = boxes
                st = list(step_t)
                st[0], st[1] = len(frames), delay
                frames.append(f)
                anim.steps.append(st)
        old_frames, moved = sp.frames, {}
        for anim in sp.anims[len(per_slot):]:
            for st in anim.steps:
                if st[0] not in moved:
                    _need(st[0] < len(old_frames), "%s: a step on a missing frame" % rel)
                    moved[st[0]] = len(frames)
                    frames.append(old_frames[st[0]].copy())
                st[0] = moved[st[0]]
        sp.frames = frames
        # nathan_spin_weapon.main
        for weapon_anim, swing_slot, delays, revolutions, boxes in spins:
            _need(weapon_anim < len(sp.anims), "%s: weapon animation %d missing" % (rel, weapon_anim))
            anim = sp.anims[weapon_anim]
            _need(len(anim.steps) == len(body.anims[swing_slot].steps) and
                  [s[1] for s in anim.steps] == [s[1] for s in body.anims[swing_slot].steps],
                  "%s: swing timing differs from the body" % rel)
            first = len(sp.frames)
            for b in boxes:
                f = sp.frames[0].copy()
                f.parts, f.boxes = [], list(b)
                sp.frames.append(f)
            tail = anim.steps[-1]
            for _ in range(revolutions):
                for i in range(len(boxes)):
                    anim.steps.append([first + i, delays[i], tail[2]])
        # nathan_mercury_assets.weapons
        sp.anims = sp.anims[:2]
        _need(len(sp.anims) == 2, "%s: Simon's weapon has fewer than two animations" % rel)
        for row in slots:
            for pose in range(3):
                anim = sp.anims[min(pose, 1)].copy()
                anim.steps = []
                for slot, repeat in ((row[pose], 1), (row[5 if pose == 1 else 4], 240)):
                    cycle = []
                    for fi, delay, tail in unsplit.anims[slot].steps:
                        f = sp.frames[0].copy()
                        f.parts, f.boxes = [], hit[fi]
                        sp.frames.append(f)
                        cycle.append([len(sp.frames) - 1, delay, tail])
                    for _ in range(repeat):
                        anim.steps.extend(list(s) for s in cycle)
                sp.anims.append(anim)
        _need(len(sp.anims) == 32, "%s: %d weapon animations (32 expected)" % (rel, len(sp.anims)))
        # nathan_firewhip_assets: the blank animation 32
        sp.frames.append(_new_frame(sp, []))
        a = sp.anims[0].copy()
        a.steps = [[len(sp.frames) - 1, 4094, sp.anims[0].steps[0][2]]]
        sp.anims.append(a)
        files[WEAPON_FOLDER + "p_wp%s.opd" % wid] = sp.to_bytes("p_wp%s.opd" % wid)
    return files, hit


def _summon_particles(spec):
    """kSummonParticles [(id, left, top, right, bottom)] and kSummonTicks [10][ticks] of (first, count)."""
    records, ticks = [], []
    for timeline in spec['particle_ticks']:
        row = []
        for particles in timeline:
            row.append((len(records), len(particles)))
            records.extend(particles)
        ticks.append(row)
    return records, ticks


def _summon_cores(spec, first):
    """kSummonCores [10][ticks] of (frame, x, y, sx, sy); frame 0 = no core that tick."""
    return [[(first + f if f else 0, x, y, sx, sy) for f, x, y, sx, sy in row] for row in spec['core_ticks']]


def _uranus_header(spec, first, summon_frames):
    lines = ['#pragma once', 'namespace harmony::nathan {', 'struct SummonPose { unsigned frame,ticks; };',
             'constexpr float kSummonOpacity=' + str(SUMMON_VISUALS['opacity']) + 'f;']
    for name, seq in zip(('Enter', 'Float', 'Exit'), spec['body']):
        lines.append('constexpr SummonPose kSummon' + name + '[] = {' + ','.join('{%d,%d}' % (first + f, t)
                                                                               for f, t in seq) + '};')
    effects = spec['effects']
    lines += ['constexpr unsigned kSummonBeamFrame=' + str(first + spec['beam']) + ';',
              'constexpr unsigned kSummonEffects[10] = {' + ','.join(str(first + s) for s, n in effects) + '};',
              'constexpr unsigned kSummonEffectFrames=' + str(effects[0][1]) + ';',
              'constexpr unsigned kMovingShieldFrames[] = {' + ','.join(str(first + f) for f in spec['shield']) + '};',
              '}']
    lines.insert(-1, 'constexpr SummonPose kBlackDogAura[] = {' + ','.join('{%d,%d}' % (first + f, t)
                                                                           for f, t in spec['aura']) + '};')
    lines.insert(-1, 'constexpr int kBlackDogAuraBounds[][4] = {' + ','.join('{' + ','.join(map(str, b)) + '}'
                                                                             for b in spec['aura_bounds']) + '};')
    lines.pop()
    lines += ['struct SummonParticle { unsigned id; int left,top,right,bottom; };',
              'struct SummonTick { unsigned first,count; };']
    records, ticks = _summon_particles(spec)
    n = str(effects[0][1])
    lines.append('struct SummonCore { unsigned frame; int x,y; unsigned sx,sy; };')
    lines.append('constexpr SummonCore kSummonCores[10][' + n + '] = {' + ','.join(
        '{' + ','.join('{' + ','.join(map(str, c)) + '}' for c in row) + '}'
        for row in _summon_cores(spec, first)) + '};')
    lines.append('constexpr SummonParticle kSummonParticles[] = {' + ','.join('{' + ','.join(map(str, p)) + '}'
                                                                              for p in records) + '};')
    lines.append('constexpr SummonTick kSummonTicks[10][' + n + '] = {' + ','.join(
        '{' + ','.join('{%d,%d}' % (a, b) for a, b in row) + '}' for row in ticks) + '};')
    lines.append('}')
    return '\n'.join(lines) + '\n'


# ------------------------------------------------------------------------------------------------ build

def build(rom, read, game_read, dive_kick, traces=None, body=None):
    """Nathan's DSS art: ({package path: bytes}, report). Paths are under BODY_FOLDER (p_nathan.opd, c_nath.col, the
    D5 pages f_nathan00.csr.. unchanged, the DSS pages f_ndss0.csr..) and WEAPON_FOLDER (p_wpf0..2.opd, c_wpf0.col,
    f_wpf0.csr). body: cotm_nathan.body_sprite's files when already made (made here otherwise); traces: as
    cotm_trace.all_traces gives them (made here otherwise, about 1.5 s). The report holds Dana's report.json
    ("report"), mercury_assets.json ("mercury_assets"), his generated headers as text ("headers") and the numbers the
    HoD proxy needs ("proxy": every header value under Dana's names, see the module docstring)."""
    try:
        return _build(rom, read, game_read, dive_kick, traces, body)
    except cn.CotmNathanError as e:
        raise CotmDssError(str(e)) from None


def _build(rom, read, game_read, dive_kick, traces, body):
    lib = rom if isinstance(rom, cn.Library) else cn.Library(rom)
    rom = lib.rom
    if body is None:
        try:
            body, _ = cn.body_sprite(lib, read, dive_kick)
        except cn.CotmNathanError as e:
            raise CotmDssError("body sprite: %s" % e) from None
    _need(isinstance(body, dict) and all(isinstance(body.get(n), (bytes, bytearray)) for n in (cn.BODY_OPD, cn.BODY_COL)),
          "the D5 body files (p_nathan.opd, c_nath.col) are needed")
    if traces is None:
        from . import cotm_trace
        try:
            traces = cotm_trace.all_traces(rom)
        except cotm_trace.TraceError as e:
            raise CotmDssError("summon traces: %s" % e) from None
    sp = Sprite(bytes(body[cn.BODY_OPD]), cn.BODY_OPD)
    _need(len(sp.anims) == 31, "p_nathan.opd: %d animations (the D5 body has 31)" % len(sp.anims))
    original = sp.copy()
    header, palettes = _col(bytes(body[cn.BODY_COL]), cn.BODY_COL)
    names = sp.doc.texture_names()
    _need(names, "p_nathan.opd: no texture pages")
    firstpage = len(names)
    src_pages = []
    for n in names:
        _need(isinstance(body.get(n), (bytes, bytearray)), "body page %s missing" % n)
        w, h, px = _page(bytes(body[n]), n)
        src_pages.append((w, px))
    page_header = bytes(body[names[0]][:ss.CSR_HEADER])
    added = []

    def page_of(page):
        if page < firstpage:
            return src_pages[page]
        _need(page - firstpage < len(added), "a part on a missing page")
        return 128, added[page - firstpage]
    images, pending = _Images(), []
    # 1-2
    fire, cast = _overlays(lib, rom, sp, original, palettes, page_of, images, pending)
    mercury_slots, mercury_report = _mercury(lib, rom, sp, original, palettes, images, pending)
    base_count = len(sp.frames)
    # 3-6
    card_specs = _cards(lib, palettes, images)
    summon = _uranus(lib, rom, palettes, images, traces)
    sal_frames, sal_seqs, sal_refs = _salamander(lib, rom, palettes, images, summon['frames'], game_read)
    all_frames, all_seqs, all_fx, all_body, all_pals, all_meta, all_body_first = _all_dss(lib, rom, images)
    padded = {name: _pad16(name, rows) for name, rows in (('kAllFx', all_fx), ('kAllBody', all_body))}
    # 7
    sizes = [im[:2] for im in images.images]
    positions, npages = _pack(sizes)
    pages = [bytearray(16384) for _ in range(npages)]
    for (w, h, px), (pg, gx, gy) in zip(images.images, positions):
        for y in range(h):
            pages[pg][(gy + y) * 128 + gx:(gy + y) * 128 + gx + w] = px[y * w:(y + 1) * w]
    added[:] = pages
    for fi, parts, palette in pending:
        overlays = []
        for x, y, index in parts:
            pg, gx, gy = positions[index]
            w, h = sizes[index]
            overlays.append(Part(x, y, firstpage + pg, gx, gy, w, h, palette << 8))
        sp.frames[fi].parts = overlays + sp.frames[fi].parts
    # 8
    gold = [c[:3] for c in _rgb5(rom, NATIVE_GOLD)]
    for white in (False, True):
        levels = WHITE_LEVELS if white else GOLD_LEVELS
        for level in range(1, levels + 1):
            palettes[(WHITE_PALETTE if white else GOLD_PALETTE) + level - 1] = _blend(
                palettes[0], [(31, 31, 31)] * 16 if white else gold, levels, level)
    cast_seconds = sum(d for _, d, _ in cast.steps) / 60
    dss_header = ('#pragma once\nnamespace harmony::nathan {\nconstexpr unsigned kBaseFrames=%d, kGoldPalette=%d, '
                  'kWhitePalette=%d, kCostumePalette=%d, kCastSlot=%d;\nconstexpr unsigned kGoldLevels=%d, '
                  'kWhiteLevels=%d;\nconstexpr float kCastSeconds=%sf;\n}\n'
                  % (base_count, GOLD_PALETTE, WHITE_PALETTE, COSTUME_PALETTE, CAST_SLOT, GOLD_LEVELS, WHITE_LEVELS,
                     format(cast_seconds, '.8f')))
    card_first = len(sp.frames)
    for index, pal in card_specs:
        pg, gx, gy = positions[index]
        for x in cn.CARD_FRAME_X:
            sp.frames.append(_new_frame(original, [Part(x, cn.CARD_FRAME_Y, firstpage + pg, gx, gy, 64, 96, pal << 8)]))
    card_header = ('#pragma once\nnamespace harmony::nathan {\nconstexpr unsigned kCardArtFirst=%d, kCardArtCount=20;\n'
                   '}\n' % card_first)
    summon_first = len(sp.frames)
    # (the view clip is for each summon's own timeline frames only: the core frame each summon has just before its
    # timeline is drawn on its own, scaled and moved by kSummonCores, and must keep all of its art; a clip over the
    # span first timeline .. last timeline also caught the cores of summons 2-10 and cut them off, user 2026-11-25)
    clipped = {f for start, count in summon['effects'] for f in range(start, start + count)}
    left, top, right, bottom = SUMMON_VISUALS['visual_clip']
    for local, parts in enumerate(summon['frames']):
        out = []
        for x, y, index, pal in parts:
            pg, gx, gy = positions[index]
            w, h = sizes[index]
            if local in clipped:
                x0, y0, x1, y1 = max(x, left), max(y, top), min(x + w, right), min(y + h, bottom)
                if x1 <= x0 or y1 <= y0:
                    continue
                gx += x0 - x
                gy += y0 - y
                x, y, w, h = x0, y0, x1 - x0, y1 - y0
            out.append(Part(x, y, firstpage + pg, gx, gy, w, h, pal << 8))
        sp.frames.append(_new_frame(original, out))
    uranus_header = _uranus_header(summon, summon_first, summon['frames'])
    summon_report = {'first_frame': summon_first, 'frames': len(summon['frames']), 'casting_resources': [87, 89, 90],
                     'effect_resources': list(range(80, 90)), 'timeline_ticks': summon['effects'][0][1],
                     'timing_hz': 59.72750057, 'reference': SUMMON_VISUALS['reference'],
                     'choreography': 'Original ARM actor trajectories, spawns, inverse affine scales and animation '
                                     'scripts; native HoD alpha and local view clipping'}
    unsplit = sp.copy()
    # 9
    layer_first = len(sp.frames)
    layers, tintable, mask_pages = _split(sp, base_count, page_of, added, firstpage)
    pages.extend(mask_pages)
    added[:] = pages
    dss_header += ('namespace harmony::nathan {\nconstexpr unsigned kBodyEffects[] = {' + ','.join(
        str(x) + 'u' for x in layers) + '};\nconstexpr bool kBodyTintable[] = {' + ','.join(
        'true' if x else 'false' for x in tintable) + '};\n}\n')
    # 10: Salamander
    sal_first = len(sp.frames)
    for parts in sal_frames:
        sp.frames.append(_new_frame(original, [Part(x, y, firstpage + positions[i][0], positions[i][1], positions[i][2],
                                                    sizes[i][0], sizes[i][1], p << 8) for x, y, i, p in parts]))
    sal_body = set(f for name, steps in sal_seqs.items() if name.startswith('MarsBody') or name in
                   ('ApolloBody', 'CrashBody') for f, t in steps)
    sal_out = ['#pragma once', 'namespace harmony::nathan {', 'struct DssPose { unsigned frame,ticks; };',
               'constexpr unsigned kSalamanderArtFirst=%d,kSalamanderArtEnd=%d;' % (sal_first, len(sp.frames))]
    for name, steps in sal_seqs.items():
        sal_out.append('constexpr DssPose k' + name + '[] = {' + ','.join('{%d,%d}' % (sal_first + f, t)
                                                                          for f, t in steps) + '};')
    mars_slots = []
    for pose in range(3):
        a = original.anims[17 if pose == 1 else 16].copy()
        a.steps = [[sal_first + f, t, original.anims[16].steps[0][2]] for f, t in sal_seqs['MarsBody' + str(pose)]]
        a.labelled(('fire sword ' + str(pose)).encode())
        mars_slots.append(len(sp.anims))
        sp.anims.append(a)
    sal_out.append('constexpr unsigned kMarsSlots[3] = {' + ','.join(map(str, mars_slots)) + '};')
    sal_out.append('inline bool SalamanderBody(unsigned f) { return ' + ' || '.join(
        'f==%d' % (sal_first + f) for f in sorted(sal_body)) + '; }')
    sal_out.append('}')
    salamander_report = dict(first_frame=sal_first, frame_count=len(sal_frames), sequences=sal_refs,
                             pulse_frame_variants=0)
    # 10: all DSS
    all_first = len(sp.frames)
    bounds = []
    for parts in all_frames:
        f = _new_frame(original, [Part(x, y, firstpage + positions[i][0], positions[i][1], positions[i][2],
                                       sizes[i][0], sizes[i][1], p << 8) for x, y, i, p in parts])
        sp.frames.append(f)
        # kAllBounds is measured here, before the 1-px foot-line lift below, as Dana's chain does: do not "fix" it
        bounds.append((min((p.x for p in f.parts), default=0), min((p.y for p in f.parts), default=0),
                       max((p.x + p.w for p in f.parts), default=0), max((p.y + p.h for p in f.parts), default=0)))
    allslots = []
    for attr in range(1, 10):
        row = []
        for pose in range(3):
            resource = (91, 94, 97, 100, 103, 106, 109, 115, 118, 121)[attr] + pose
            seq = all_seqs[all_body[resource - 94][0]]
            a = original.anims[17 if pose == 1 else 16].copy()
            a.steps = []
            elapsed, last = 0, 0
            for frame, t in seq:
                elapsed += t * 60 / 59.72750057
                end = round(elapsed)
                a.steps.append([all_first + frame, max(1, end - last), original.anims[16].steps[0][2]])
                last = end
            a.labelled(('mars %d %d' % (attr, pose)).encode())
            row.append(len(sp.anims))
            sp.anims.append(a)
        allslots.append(row)
    poses, desc = [], []
    for seq in all_seqs:
        desc.append((len(poses), len(seq), sum(t for f, t in seq)))
        poses.extend((all_first + f, t) for f, t in seq)
    all_out = ['#pragma once', 'namespace harmony::nathan {',
               'constexpr unsigned kAllDssFirst=%d,kAllDssBodyFirst=%d,kAllDssEnd=%d;'
               % (all_first, all_first + all_body_first, len(sp.frames)),
               'struct DssSequence {unsigned offset,count,ticks;};',
               'constexpr DssPose kAllPoses[] = {' + ','.join('{%d,%d}' % p for p in poses) + '};',
               'constexpr DssSequence kAllSequences[] = {' + ','.join('{' + ','.join(map(str, d)) + '}'
                                                                      for d in desc) + '};']
    for name in ('kAllFx', 'kAllBody'):
        all_out.append('constexpr unsigned ' + name + '[][16] = {' + ','.join(
            '{' + ','.join(map(str, row)) + '}' for row in padded[name]) + '};')
    wind = lib.resource("effects", 36)
    lookup = {key: frame for key, (frame, t) in zip(wind.frames, all_seqs[all_fx[36 - 10][0]])}
    try:
        wind_slashes = [[[all_first + lookup[k] for k in row] for row in pose] for pose in WIND_SLASHES]
        wind_charge = [all_first + lookup[k] for k in (7, 12, 17, 22)]
    except KeyError as e:
        raise CotmDssError("effect 36: wind frame %s missing" % e) from None
    all_out.append('constexpr unsigned kWindSlashes[3][4][4] = {' + ','.join(
        '{' + ','.join('{' + ','.join(map(str, row)) + '}' for row in pose) + '}' for pose in wind_slashes) + '};')
    all_out.append('constexpr unsigned kWindChargeFrames[4] = {' + ','.join(map(str, wind_charge)) + '};')
    all_out.append('constexpr unsigned kAllMarsSlots[10][3] = {{kMarsSlots[0],kMarsSlots[1],kMarsSlots[2]},' + ','.join(
        '{' + ','.join(map(str, row)) + '}' for row in allslots) + '};')
    all_out.append('constexpr int kAllBounds[][4] = {' + ','.join('{' + ','.join(map(str, b)) + '}'
                                                                  for b in bounds) + '};')
    all_out += ['inline bool AllDssBody(unsigned f){return f>=kAllDssBodyFirst && f<kAllDssEnd;}', '}']
    all_report = dict(first_frame=all_first, body_first_frame=all_first + all_body_first, frame_count=len(all_frames),
                      palette_count=len(all_pals), sequences=all_meta, original_body_clips_preserved=82,
                      new_melee_clips=27)
    # 10: pages, costume rows, foot line, files
    files = {}
    for n in names:
        files[BODY_FOLDER + n] = bytes(body[n])
    for i, px in enumerate(pages):
        name = 'f_ndss%d.csr' % i
        files[BODY_FOLDER + name] = _csr(page_header, px, name)
        sp.doc.textures.append(ss.texture_entry(name))
    custom = [tuple(round(v * 31 / 255) for v in rgb) + (0,) for rgb in COSTUME_RGB]
    custom[0] = palettes[0][0]
    for i in range(96):
        palettes[96 + i] = list(palettes[i])
    palettes[96] = custom
    for white in (False, True):
        levels = WHITE_LEVELS if white else GOLD_LEVELS
        start = 80 if white else 16
        for level in range(1, levels + 1):
            palettes[96 + start + level - 1] = _blend(custom, [(31, 31, 31)] * 16 if white else gold, levels, level)
    # kAllBounds and the summon hit boxes were measured before this lift, as Dana's chain does; do not "fix" that
    _lift(sp.frames + unsplit.frames, FOOT_LINE_SHIFT)
    files[BODY_FOLDER + cn.BODY_COL] = _col_bytes(header, palettes, cn.BODY_COL)
    files[BODY_FOLDER + cn.BODY_OPD] = sp.to_bytes(cn.BODY_OPD)
    _need(len(sp.anims) == 112, "p_nathan.opd: %d animations (112 expected)" % len(sp.anims))
    _need(len(sp.frames) == layer_first + sum(x != NONE for x in layers) + len(sal_frames) + len(all_frames),
          "p_nathan.opd: frame count")
    for old, new in ((16, 31), (17, 32), (28, 33), (29, 34)):
        _need([d for _, d, _ in sp.anims[old].steps] == [d for _, d, _ in sp.anims[new].steps] and
              [sp.frames[f].boxes for f, _, _ in sp.anims[old].steps] ==
              [sp.frames[f].boxes for f, _, _ in sp.anims[new].steps], "slot %d: timing or hitboxes differ" % new)
    # weapons (D5 body after clear_body: its boxes do not matter, only pixels; unsplit after the lift)
    weapon_files, _ = _weapon_sprites(read, original, lambda p: src_pages[p], unsplit, page_of, mercury_slots)
    files.update(weapon_files)
    wp_page = _read(read, "opd/weapon/wp/f_wpaa.csr")
    _need(len(wp_page) >= ss.CSR_HEADER and wp_page[0x24] != 1, "f_wpaa.csr: not a 4-bit page")
    files[WEAPON_FOLDER + WEAPON_PAGE] = _csr(wp_page[:ss.CSR_HEADER], bytes(16384), "f_wpaa.csr")
    wp_col_header, _ = _col(_read(read, "opd/weapon/wp/c_wpaa.col"), "c_wpaa.col")
    files[WEAPON_FOLDER + WEAPON_COL] = _col_bytes(
        wp_col_header, all_pals + [[(0, 0, 0, 0)] * 16] * (256 - len(all_pals)), WEAPON_COL)
    dss_header += ("namespace harmony::nathan {\nconstexpr unsigned kMercurySlots[10][6] = {\n" + "\n".join(
        "  {" + ",".join(map(str, row)) + "}," for row in mercury_slots) + "\n};\n}\n")
    report = {'slots': {'31': 'fire standing/air whip', '32': 'fire crouching whip', '33': 'fire standing spin',
                        '34': 'fire crouching spin'},
              'native_effect': 0, 'standing_script': '0x479430', 'crouching_script': '0x479498',
              'spin_adaptation': 'Original spin pixels outside body bounds use the native fire palette',
              'casting_slot': CAST_SLOT, 'casting_source': 53, 'casting_ticks': sum(d for _, d, _ in cast.steps),
              'base_frames': base_count, 'frame_count': len(sp.frames), 'gold_palette': GOLD_PALETTE,
              'white_palette': WHITE_PALETTE, 'effect_layer_frames': sum(x != NONE for x in layers),
              'palette_frame_variants': 0,
              'palette_effect': 'Native DSS gold palette 0x08456524, 64 blend levels; 16 white fade levels; BGR file '
                                'order',
              'mercury_combinations': 10, 'mercury_body_slots': mercury_slots,
              'mp_per_swing': [6, 2, 6, 8, 6, 6, 10, 10, 20, 40],
              'str_percent': [105, 71, 110, 100, 110, 89, 87, 100, 122, 141],
              'original_animation_steps_and_hitboxes_unchanged': True, 'timings_and_hitboxes_unchanged': True,
              'card_illustration_frames': {'first': card_first, 'count': 40, 'source_gfx_table': '0866CFEC',
                                           'source_palette_table': '0866D03C'},
              'new_texture_pages': len(pages), 'uranus': summon_report, 'salamander': salamander_report,
              'all_dss': all_report}
    headers = {'nathan_dss_assets.h': dss_header, 'nathan_card_swap_assets.h': card_header,
               'nathan_uranus_assets.h': uranus_header, 'nathan_salamander_assets.h': '\n'.join(sal_out) + '\n',
               'nathan_all_dss_assets.h': '\n'.join(all_out) + '\n'}
    proxy = {'kBaseFrames': base_count, 'kCastSlot': CAST_SLOT, 'kCastSeconds': round(cast_seconds, 8),
             'kGoldPalette': GOLD_PALETTE, 'kWhitePalette': WHITE_PALETTE, 'kCostumePalette': COSTUME_PALETTE,
             'kGoldLevels': GOLD_LEVELS, 'kWhiteLevels': WHITE_LEVELS, 'fire_palette': fire,
             'kBodyEffects': layers, 'kBodyTintable': tintable, 'kCardArtFirst': card_first, 'kCardArtCount': 20,
             'kMercurySlots': mercury_slots,
             'summon': {'first_frame': summon_first, 'beam_frame': summon_first + summon['beam'],
                        'effects': [summon_first + s for s, _ in summon['effects']],
                        'effect_frames': summon['effects'][0][1],
                        'enter_float_exit': [[(summon_first + f, t) for f, t in seq] for seq in summon['body']],
                        'shield': [summon_first + f for f in summon['shield']],
                        'black_dog_aura': [(summon_first + f, t) for f, t in summon['aura']],
                        # kSummonCores[10][448]: (frame, x, y, sx, sy) per tick; frame 0 = no core this tick
                        'cores': [[(summon_first + f if f else 0, x, y, sx, sy) for f, x, y, sx, sy in row]
                                  for row in summon['core_ticks']]},
             'kSalamanderArtFirst': sal_first, 'kMarsSlots': mars_slots, 'kAllDssFirst': all_first,
             'kAllDssBodyFirst': all_first + all_body_first,
             # kAllMarsSlots[attribute 0-9][pose]: row 0 (Salamander) is kMarsSlots, as Dana's header
             'kAllMarsSlots': [list(mars_slots)] + allslots,
             'frames': len(sp.frames), 'animations': len(sp.anims), 'pages': len(names) + len(pages)}

    def pose_list(seq, first):
        return [[first + f, t] for f, t in seq]
    particles, particle_ticks = _summon_particles(summon)
    # every other value of Dana's generated headers, under his names
    proxy.update({
        'kSummonOpacity': SUMMON_VISUALS['opacity'],
        'kSummonEnter': pose_list(summon['body'][0], summon_first),
        'kSummonFloat': pose_list(summon['body'][1], summon_first),
        'kSummonExit': pose_list(summon['body'][2], summon_first),
        'kSummonBeamFrame': summon_first + summon['beam'],
        'kSummonEffects': [summon_first + s for s, _ in summon['effects']],
        'kSummonEffectFrames': summon['effects'][0][1],
        'kMovingShieldFrames': [summon_first + f for f in summon['shield']],
        'kBlackDogAura': pose_list(summon['aura'], summon_first),
        'kBlackDogAuraBounds': [list(b) for b in summon['aura_bounds']],
        'kSummonCores': [[list(c) for c in row] for row in _summon_cores(summon, summon_first)],
        'kSummonParticles': [list(r) for r in particles],
        'kSummonTicks': [[list(t) for t in row] for row in particle_ticks],
        'kSalamanderArtEnd': sal_first + len(sal_frames)})
    for name, steps in sal_seqs.items():
        proxy['k' + name] = pose_list(steps, sal_first)
    proxy.update({
        'SalamanderBody': [sal_first + f for f in sorted(sal_body)],
        'kAllDssEnd': all_first + len(all_frames),
        'kAllPoses': [list(p) for p in poses], 'kAllSequences': [list(d) for d in desc],
        'kAllFx': padded['kAllFx'], 'kAllBody': padded['kAllBody'],
        'kWindSlashes': wind_slashes, 'kWindChargeFrames': wind_charge,
        'kAllBounds': [list(b) for b in bounds]})
    rep = {'report': report, 'mercury_assets': mercury_report, 'headers': headers, 'proxy': proxy,
           'images': len(images.images), 'files': {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}}
    return files, rep
