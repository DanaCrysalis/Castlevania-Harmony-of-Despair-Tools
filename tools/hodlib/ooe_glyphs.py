"""The Glyphs mod's art (Refectio and Arma Custos), made on the player's machine: Dana's (CVHDmods mods/glyphs,
ported with permission) refectio_fx.py and arma_custos.py, written with our own sprite writers (hodlib/sotn_sprites.py)
so the files come out byte for byte as Dana's tools write them.

  Refectio     data/opd/skill/rfx/p_rfx00.opd, f_rfx00.csr (+ f_rfx00_<k>.csr), c_rfx00.col
               from the player's Order of Ecclesia (USA) ROM when they gave it (so/p_rbc05.dat, sc2/f_rbc05.dat and
               palette 1 of the effect entry at ROM 0xF7EBC), else Dana's own generated art (refectio_fx.generated_art:
               procedural, no game bytes)
  Arma Custos  data/opd/skill/acx/p_acx00.opd, f_acx00*.csr, c_acx00.col, from the ROM only (so/p_rbc09.dat,
               sc2/f_rbc09.dat, palettes 0 and 1 of the effect entry at 0xF7EFC); without it there is no art

The container is the game's own Harmony of Despair sprite data/opd/skill/rbc/p_rbc08.opd (its info and palette block,
the first frame's head and the first part's tail), with f_rbc08.csr's page header and c_rbc08.col's palette header, as
Dana's write_art uses them. The ROM's palette blocks are not found by following the effect table's pointer here: the
USA ROM is fixed, so the mod takes the 68 bytes there (flags, count, palettes 0 and 1) at the offsets the author
resolved once (PALETTE_BLOCKS), each sha256-pinned by the mod's resources block.

Frame layouts (the HoD proxy draws by these numbers: the feature settings of the same names; a recipe whose numbers
differ from what this converter makes is refused):
  Refectio     ring A 0-5, ring B 6-11, attached plume 12-19, flecks 20-25, plume strips 26-105 (10 per plume frame)
  Arma Custos  ring A 0-5, ring B 6-11 (tilted the other way), head poses 12-14
"""
import hashlib
import math
import struct

from . import sotn_sprites as ss

PAGE = 128
TEMPLATE = "opd/skill/rbc/"                   # (under data/: the game's own effect sprite used as the container)
TEMPLATE_FILES = ("p_rbc08.opd", "f_rbc08.csr", "c_rbc08.col")
REFECTIO_FOLDER, ARMA_FOLDER = "data/opd/skill/rfx/", "data/opd/skill/acx/"
REFECTIO_NAME, ARMA_NAME = "rfx00", "acx00"

# Refectio (refectio_fx.py)
RING_FRAMES, WISP_FRAMES = 6, 8
RING_A0, RING_B0, WISP0 = 0, RING_FRAMES, 2 * RING_FRAMES
FLECK_FRAMES, SMOKE_BANDS = 6, 10
FLECK0 = WISP0 + WISP_FRAMES
SMOKE_BAND0 = FLECK0 + FLECK_FRAMES
REFECTIO_FRAMES = SMOKE_BAND0 + WISP_FRAMES * SMOKE_BANDS
REFECTIO_LAYOUT = {"ring_frames": RING_FRAMES, "ring_a0": RING_A0, "ring_b0": RING_B0, "wisp_frames": WISP_FRAMES,
                   "fleck0": FLECK0, "fleck_frames": FLECK_FRAMES, "smoke_band0": SMOKE_BAND0, "smoke_bands": SMOKE_BANDS}
# Arma Custos (arma_custos.py)
HEAD_FRAMES = 3
HEAD0 = 2 * RING_FRAMES
ARMA_FRAMES = HEAD0 + HEAD_FRAMES
ARMA_LAYOUT = {"ring_frames": RING_FRAMES, "ring_a0": 0, "ring_b0": RING_FRAMES, "head0": HEAD0}
RING_TILT, RING_SQUASH = 75.0, 0.5
LAYOUTS = {"refectio": REFECTIO_LAYOUT, "arma-custos": ARMA_LAYOUT}

# The player's Order of Ecclesia (USA) ROM (game code YR9E): what is read, and Dana's SHA-1 checks of it
OOE_GAME_CODE = "YR9E"
REFECTIO_SPRITE, REFECTIO_TEXTURE = "so/p_rbc05.dat", "sc2/f_rbc05.dat"
ARMA_SPRITE, ARMA_TEXTURE = "so/p_rbc09.dat", "sc2/f_rbc09.dat"
# (ROM offset of the palette block each effect entry points to: 0xF7EBC -> 0x020D601C, 0xF7EFC -> 0x020D614C in ARM9,
# loaded from ROM 0x4000 at 0x02000000; 4 bytes of flags and count, then 16-colour palettes)
PALETTE_BLOCKS = {"refectio": (0xDA01C, 68), "arma-custos": (0xDA14C, 68)}
OOE_SHA1 = {REFECTIO_SPRITE: "8505362fc1eeb964ee4aaa1031cffa5ccb05618d",
            REFECTIO_TEXTURE: "bc0e976e03e782e6e8559f33b8b8939eed1d660f",
            ARMA_SPRITE: "8db139151e2c9d56c2cad020352bcd7a254c1088",
            ARMA_TEXTURE: "d1668d677f16baafde5c0f2a46ec52e1f0e1bb8c"}
REFECTIO_PALETTE, REFECTIO_PALETTE_SHA1 = 1, "a00b11ffc09d7132d3676a05a76985a6b9971909"   # (palette 1's 32 bytes)
ARMA_PALETTES_SHA1 = "8bf645a06d415423a57b83aa2a25746d16cad3f5"                          # (palettes 0 and 1, 64 bytes)


def range_key(offset, size):
    """How a converter names a range of the ROM among its inputs (beside file paths)."""
    return "@0x%X:%d" % (offset, size)


REFECTIO_INPUTS = (REFECTIO_SPRITE, REFECTIO_TEXTURE, range_key(*PALETTE_BLOCKS["refectio"]))
ARMA_INPUTS = (ARMA_SPRITE, ARMA_TEXTURE, range_key(*PALETTE_BLOCKS["arma-custos"]))


class GlyphArtError(ValueError):
    pass


def _need(cond, what):
    if not cond:
        raise GlyphArtError(what)


# ------------------------------------------------------------------ Refectio's generated art (Dana's, procedural)
def raster(width, height, shade):
    """Sample four points per HoD pixel and quantize light to 4-bit indices."""
    pixels = []
    for y in range(-height // 2, height // 2):
        for x in range(-width // 2, width // 2):
            light = sum(shade(x + u, y + v) for u in (0.25, 0.75) for v in (0.25, 0.75)) / 4
            pixels.append(min(15, round(light * 15)))
    return width, height, pixels, -width // 2, -height // 2


def ring(step, direction):
    """A growing ellipse whose brighter leading edge sweeps around the rim."""
    radius = (14, 21, 27, 33, 37, 40)[step]
    strength = (0.77, 0.96, 1, 0.86, 0.56, 0.32)[step]
    tilt = math.radians(direction * 43)
    c, s = math.cos(tilt), math.sin(tilt)

    def shade(x, y):
        u, v = (c * x + s * y) / radius, (-s * x + c * y) / (radius * 0.44)
        angle = math.atan2(v, u)
        distance = abs(math.hypot(u, v) - 1) * radius * 0.64
        sweep = (0.5 + 0.5 * math.cos(angle - direction * (step * 0.9 + 1))) ** 3
        core = math.exp(-2.5 * distance ** 2)
        glow = math.exp(-0.55 * distance ** 2)
        return strength * (0.69 * core + 0.31 * glow) * (0.48 + 0.52 * sweep)

    return raster(72, 68, shade)


def wisp(step):
    """A curled plume with widening, dissipating strands."""
    progress = step / (WISP_FRAMES - 1)
    width = 1.30 + 1.80 * progress
    height = 10 + 8 * progress
    strength = (0.45, 0.78, 0.9, 0.82, 0.65, 0.44, 0.25, 0.11)[step]

    def shade(x, y):
        t = (y + height * 0.72) / height
        envelope = math.exp(-9 * (t - 0.42) ** 2)
        curl = math.sin(t * 6.1 + step * 0.38) * (1.8 + progress)
        core = math.exp(-0.5 * ((x - curl) / width) ** 2)
        eddy = 2.4 * math.cos(8 * t - step * 0.4)
        filament = math.exp(-1.3 * ((x - curl + eddy) / width) ** 2)
        breaks = 0.80 + 0.20 * math.sin(t * 13 - step * 0.7)
        return strength * envelope * (0.73 * core + 0.27 * filament) * breaks

    return raster(20, 28, shade)


def flicker(step):
    """A small detached mote from the generated smoke."""
    phase = step * 1.7

    def shade(x, y):
        curl = math.sin(y * 0.9 + phase)
        return 0.8 * math.exp(-0.66 * (x - curl) ** 2 - 0.30 * y ** 2)

    return raster(8, 8, shade)


def add_smoke_bands(frames):
    """Reference rows of the plume texture so the game can warp it in strips."""
    for frame in frames[WISP0:FLECK0]:
        _need(len(frame) == 1, "a plume frame has %d parts, not one" % len(frame))
        (x, y, page, u, v, w, h, flags), = frame
        for band in range(SMOKE_BANDS):
            top = band * h // SMOKE_BANDS
            height = (band + 1) * h // SMOKE_BANDS - top
            frames.append([(x, y + top, page, u, v + top, w, height, flags)] if height else [])
    return frames


def refectio_generated():
    """(frames, pages, palette): Dana's generated_art()."""
    images = [ring(step, direction) for direction in (1, -1) for step in range(RING_FRAMES)]
    images.extend(wisp(step) for step in range(WISP_FRAMES))
    images.extend(flicker(step) for step in range(FLECK_FRAMES))
    frames, pages = [], []
    x, y, row = 0, 0, 0
    for width, height, pixels, origin_x, origin_y in images:
        occupied = [(i % width, i // width) for i, value in enumerate(pixels) if value]
        left = min(u for u, _ in occupied)
        top = min(v for _, v in occupied)
        right = max(u for u, _ in occupied) + 1
        bottom = max(v for _, v in occupied) + 1
        part_width, part_height = right - left, bottom - top
        if x + part_width > PAGE:
            x, y, row = 0, y + row, 0
        if not pages or y + part_height > PAGE:
            pages.append([0] * (PAGE * PAGE))
            x, y, row = 0, 0, 0
        page = pages[-1]
        for v in range(part_height):
            start = (y + v) * PAGE + x
            source = (top + v) * width + left
            page[start:start + part_width] = pixels[source:source + part_width]
        if WISP0 <= len(frames) < FLECK0:   # (the generated plumes are shorter than the DS art: lifted to the torso)
            origin_y -= 13
        frames.append([(origin_x + left, origin_y + top, len(pages) - 1, x, y, part_width, part_height, 0)])
        x += part_width
        row = max(row, part_height)
    palette = [(round(27 * (i / 15) ** 1.45), round(31 * (i / 15) ** 0.82), round(30 * (i / 15) ** 0.90))
               for i in range(16)]
    return add_smoke_bands(frames), pages, palette


# ------------------------------------------------------------------ Refectio from the ROM (Dana's read_ooe_art)
def refectio_ooe(sprite, texture, block):
    """(frames, pages, palette) from the ROM's so/p_rbc05.dat, sc2/f_rbc05.dat and the effect's palette block."""
    for name, data in ((REFECTIO_SPRITE, sprite), (REFECTIO_TEXTURE, texture)):
        _need(hashlib.sha1(data).hexdigest() == OOE_SHA1[name], "unexpected %s data (not the USA ROM's)" % name)
    _need(len(block) == PALETTE_BLOCKS["refectio"][1], "short palette block")
    flags, count = struct.unpack_from("<HH", block, 0)
    colors = block[4 + 32 * REFECTIO_PALETTE:4 + 32 * REFECTIO_PALETTE + 32]
    _need(flags == 0x100 and count > REFECTIO_PALETTE and hashlib.sha1(colors).hexdigest() == REFECTIO_PALETTE_SHA1,
          "unexpected Refectio palette data")
    try:
        parts_at, _, frames_at, steps_at, anims_at = struct.unpack_from("<5I", sprite, 4)
        frame_ids = []
        for anim, (count, hold) in enumerate(((RING_FRAMES, 2), (WISP_FRAMES, 3))):
            step_count, _, start = struct.unpack_from("<HHI", sprite, anims_at + anim * 8)
            _need(step_count == count, "animation %d has %d steps, not %d" % (anim, step_count, count))
            steps = [struct.unpack_from("<HH", sprite, steps_at + start + i * 8) for i in range(count)]
            _need(all(ticks == hold for _, ticks in steps), "animation %d's holds are not %d" % (anim, hold))
            frame_ids.append([frame for frame, _ in steps])
        page = [index for byte in texture for index in (byte & 15, byte >> 4)]
        flipped_page = [page[r + x] for r in range(0, len(page), PAGE) for x in range(PAGE - 1, -1, -1)]
        palette = [(c & 31, (c >> 5) & 31, (c >> 10) & 31) for c in struct.unpack("<16H", colors)]

        def frame_parts(frame, is_ring):
            at = frames_at + frame * 12
            n = sprite[at + 3]
            offset, = struct.unpack_from("<I", sprite, at + 8)
            pieces = []
            for i in range(n):
                x, y, u, v, w, h, page_index, flip, _, _ = struct.unpack_from("<hhHHHHBBBB", sprite,
                                                                              parts_at + offset + i * 16)
                _need(page_index == 0 and flip in (0, 2), "unexpected part in frame %d" % frame)
                if is_ring:   # (HoD supplies a torso anchor for the rings)
                    y += 30
                if flip:
                    u = PAGE - u - w
                pieces.append((x, y, int(bool(flip)), u, v, w, h, 0))
            return pieces

        rings = [frame_parts(f, True) for f in frame_ids[0]]
        ring_a = [[p for p in f if p[2] == 0] for f in rings]
        ring_b = [[p for p in f if p[2] == 1] for f in rings[1:]] + [[]]   # (HoD's second ring bank starts a pose later)
        smoke = [frame_parts(f, False) for f in frame_ids[1]]
        first_fleck = max(frame_ids[1]) + 1
        flecks = [frame_parts(i, False) for i in range(first_fleck, first_fleck + FLECK_FRAMES)]
    except (struct.error, IndexError) as e:
        raise GlyphArtError("damaged Refectio sprite (%s)" % e) from None
    return add_smoke_bands(ring_a + ring_b + smoke + flecks), [page, flipped_page], palette


# ------------------------------------------------------------------ Arma Custos from the ROM (Dana's ooe_art)
def crop(canvas, size, origin):
    xs = [i % size for i, v in enumerate(canvas) if v]
    ys = [i // size for i, v in enumerate(canvas) if v]
    if not xs:
        return (0, 0, [], 0, 0)
    x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    return (x1 - x0, y1 - y0, [canvas[y * size + x] for y in range(y0, y1) for x in range(x0, x1)], x0 - origin, y0 - origin)


def tilt(image, degrees, squash):
    """Squash vertically, then rotate (nearest pixel) around the origin, as the DS does."""
    w, h, px, ox, oy = image
    if not w:
        return image
    r = int(math.ceil(max(math.hypot(x, y) for x in (ox, ox + w) for y in (oy, oy + h)))) + 2
    size = 2 * r
    out = [0] * (size * size)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    for v in range(size):
        for u in range(size):
            x, y = u - r + 0.5, v - r + 0.5
            sx, sy = c * x + s * y, (-s * x + c * y) / squash
            ix, iy = math.floor(sx) - ox, math.floor(sy) - oy
            if 0 <= ix < w and 0 <= iy < h:
                out[v * size + u] = px[iy * w + ix]
    return crop(out, size, r)


def arma_ooe(so, page, block):
    """([(image, palette number)], [palette 0, palette 1]) from so/p_rbc09.dat, sc2/f_rbc09.dat and the palette block."""
    for name, data in ((ARMA_SPRITE, so), (ARMA_TEXTURE, page)):
        _need(hashlib.sha1(data).hexdigest() == OOE_SHA1[name], "unexpected %s data (not the USA ROM's)" % name)
    _need(len(block) == PALETTE_BLOCKS["arma-custos"][1], "short palette block")
    flag, count = struct.unpack_from("<HH", block, 0)
    palbytes = block[4:4 + 64]
    _need(flag == 0x100 and count >= 2 and hashlib.sha1(palbytes).hexdigest() == ARMA_PALETTES_SHA1,
          "unexpected Arma Custos palette data")
    try:
        parts_at, _, frames_at = struct.unpack_from("<III", so, 4)
        pixels = [n for b in page for n in (b & 15, b >> 4)]
        palettes = [[((c & 31), (c >> 5) & 31, (c >> 10) & 31) for c in struct.unpack_from("<16H", palbytes, 32 * k)]
                    for k in range(2)]
        for p in palettes:
            p[0] = (0, 0, 0)

        def compose(i, dy=0):
            f = frames_at + 12 * i
            n = so[f + 3]
            po = struct.unpack_from("<I", so, f + 8)[0]
            size = 192
            o = size // 2
            canvas = [0] * (size * size)
            for k in reversed(range(n)):
                q = parts_at + po + 16 * k
                x, y, gx, gy, w, h = struct.unpack_from("<hhHHHH", so, q)
                fl = so[q + 15]
                for yy in range(h):
                    for xx in range(w):
                        v = pixels[(gy + (h - 1 - yy if fl & 1 else yy)) * PAGE + gx + (w - 1 - xx if fl & 2 else xx)]
                        X, Y = o + x + xx, o + y + yy + dy
                        if v and 0 <= X < size and 0 <= Y < size:
                            canvas[Y * size + X] = v
            return crop(canvas, size, o)
        full = [compose(i) for i in (2, 3)]   # (ring frames centred on the ring: the fullest frames 2 and 3)
        cy = round(sum(img[4] + img[1] / 2 for img in full) / 2)
        rings = [compose(i, -cy) for i in range(RING_FRAMES)]
        heads = [compose(RING_FRAMES + k) for k in range(HEAD_FRAMES)]   # (OoE frames 6-8, origin kept)
    except (struct.error, IndexError) as e:
        raise GlyphArtError("damaged Arma Custos sprite (%s)" % e) from None
    images = [(tilt(i, RING_TILT, RING_SQUASH), 0) for i in rings] + \
        [(tilt(i, -RING_TILT, RING_SQUASH), 0) for i in rings] + [(i, 1) for i in heads]
    return images, palettes


def arma_pack(images):
    """(frames, pages): Dana's pack()."""
    pages, frames = [], []
    cx = cy = row = 0
    page = None
    for (w, h, px, ox, oy), pal in images:
        if not w:
            frames.append([])
            continue
        _need(w <= PAGE and h <= PAGE, "an image larger than a page")
        if page is None or cx + w > PAGE:
            cx, cy, row = 0, cy + row, 0
        if page is None or cy + h > PAGE:
            page = [0] * (PAGE * PAGE)
            pages.append(page)
            cx = cy = row = 0
        for y in range(h):
            page[(cy + y) * PAGE + cx:(cy + y) * PAGE + cx + w] = px[y * w:(y + 1) * w]
        frames.append([(ox, oy, len(pages) - 1, cx, cy, w, h, pal << 8)])
        cx += w
        row = max(row, h)
    return frames, pages


# ------------------------------------------------------------------ the HoD files (Dana's write_art)
def write_files(name, frames, pages, palettes, read, five_bit=False):
    """{file name: bytes}: p_<name>.opd, f_<name>[_k].csr, c_<name>.col in the game's p_rbc08 container.
    read(rel under data/) -> bytes. five_bit: refuse a palette template that is not 5-bit (Refectio's check)."""
    try:
        template = ss.OpdDoc(read(TEMPLATE + "p_rbc08.opd"))
    except ss.SotnSpriteError as e:
        raise GlyphArtError("the game's p_rbc08.opd: %s" % e) from None
    csr = read(TEMPLATE + "f_rbc08.csr")
    col = read(TEMPLATE + "c_rbc08.col")
    _need(len(csr) >= ss.CSR_HEADER and len(col) >= 0x20 + 4096 * 4, "the game's rbc08 page or palette is short")
    csr_header, col_header = csr[:ss.CSR_HEADER], col[:0x20]
    _need(not five_bit or col_header[0x1F] == 2, "5-bit palette template expected")
    _need(csr_header[0x24] != 1, "4-bit page template expected")
    _need(template.frames and template.frame_parts(0), "the game's p_rbc08.opd has no first part")
    head = template.frame_head(0)
    _need(struct.unpack_from(">hh", head, 33) == (0, 0), "template frame pivot is not at the origin")
    rec = template.frames[0]
    at = 45 + 8 * struct.unpack_from(">H", rec, 39)[0]
    tail = rec[at + 16:at + 22]
    out = {}
    names = ["f_%s%s.csr" % (name, "_%d" % k if k else "") for k in range(len(pages))]
    template.palette = "c_%s.col" % name
    template.textures = [ss.texture_entry(n) for n in names]
    template.frames = [ss.frame_record(head, [], [tuple(p) + (tail,) for p in parts]) for parts in frames]
    template.anims = []
    for n, px in zip(names, pages):
        _need(max(px, default=0) < 16, "pixel index too large for the page depth")
        out[n] = ss.csr_bytes(csr_header, PAGE, PAGE, px)
    entries = [[0, 0, 0, 0] for _ in range(4096)]
    for k, pal in enumerate(palettes):
        for i, (r, g, b) in enumerate(pal):
            entries[16 * k + i] = [b, g, r, 0]
    try:
        out["c_%s.col" % name] = ss.col_bytes(col_header, entries)
    except ss.SotnSpriteError as e:
        raise GlyphArtError(str(e)) from None
    data = template.to_bytes()
    back = ss.OpdDoc(data)
    _need(len(back.frames) == len(frames) and [len(back.frame_parts(i)) for i in range(len(frames))] ==
          [len(f) for f in frames], "the written sprite does not read back")
    out["p_%s.opd" % name] = data
    return out


def check_layout(glyph, layout, frames, pages):
    """Refuse art whose frame layout is not the one the recipe names (the proxy draws by these numbers)."""
    want = LAYOUTS[glyph]
    if layout != want:
        raise GlyphArtError("%s: the recipe's frame layout %s is not this converter's %s" % (glyph, layout, want))
    total = (layout["smoke_band0"] + layout["wisp_frames"] * layout["smoke_bands"] if glyph == "refectio"
             else layout["head0"] + HEAD_FRAMES)
    _need(len(frames) == total, "%s: %d frames made, the layout needs %d" % (glyph, len(frames), total))
    for f in frames:
        for p in f:
            _need(0 <= p[2] < len(pages), "%s: a part uses page %d of %d" % (glyph, p[2], len(pages)))


def refectio_files(rom, read, layout=REFECTIO_LAYOUT):
    """{file name: bytes} of Refectio's art. rom: read_file(input key) over the ROM's files (REFECTIO_INPUTS), or None
    for Dana's generated art."""
    if rom is None:
        frames, pages, palette = refectio_generated()
    else:
        frames, pages, palette = refectio_ooe(*(rom.read_file(k) for k in REFECTIO_INPUTS))
    check_layout("refectio", layout, frames, pages)
    return write_files(REFECTIO_NAME, frames, pages, [palette], read, five_bit=True)


def arma_custos_files(rom, read, layout=ARMA_LAYOUT):
    """{file name: bytes} of Arma Custos's art from the ROM (ARMA_INPUTS); None without one (no art)."""
    if rom is None:
        return {}
    images, palettes = arma_ooe(*(rom.read_file(k) for k in ARMA_INPUTS))
    frames, pages = arma_pack(images)
    check_layout("arma-custos", layout, frames, pages)
    return write_files(ARMA_NAME, frames, pages, palettes, read)
