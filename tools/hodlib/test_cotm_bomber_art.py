"""The Skeleton Bomber's art (hodlib/cotm_bomber_art.py), byte for byte against Dana's own builder.

Dana's tools are never run (CVHDmods rule: read, never execute). DANA below is a line-for-line transcription of them,
from work/cvhdmods_dl/x/CVHDmods-main:
  mods/catacombs/tools/skeleton_bomber_art.py   cotm(), animation(), write(), build_body(), build_shot(), blast_box()
  mods/catacombs/tools/catacombs_enemies.py     picture_canvas() for enemy 7 (its DXT1 writer left out: ours writes the
                                                picture as Enemy Maker portraits)
  core/tools/cotm_sprites.py, poison_worm_art._lz77, hodsprite.py   test_cotm_enemy_art.DANA's and
                                                test_ooe_glyphs.DANA's transcriptions, reused (hodsprite.clone is
                                                copy.deepcopy)
The only other changes: paths are parameters (the ROM and the template folders are passed in), and the ROM check can
be left off for synthetic bytes. The transcription uses Pillow as Dana's tools do; without it those comparisons are
skipped. The converter itself uses neither.

  .venv/Scripts/python.exe -I tools/hodlib/test_cotm_bomber_art.py
Synthetic checks always; with the 8-bit DLC's Bat and DLC 02's Legion in the game in use (gamepaths.detect(),
paths.json) and the player's "Castlevania - Circle of the Moon (USA).zip" in the checkout's root, the ROM checks.
Nothing is written but a temp folder; the ROM and the game's files are only read.
"""
import copy
import hashlib
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from hodlib import cotm_bomber_art as ba, cotm_gfx as cg, sotn_sprites as ss  # noqa: E402
import test_cotm_enemy_art as tea  # noqa: E402  (ROM loader, synthetic helpers, Dana's cotm_sprites transcription)

Image = tea.Image
HS = tea.HS if Image is not None else None
FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, part=""):
    try:
        fn()
    except cg.CotmGfxError as e:
        check(part in str(e), "%s (%s)" % (what, e))
        return
    except Exception as e:  # noqa: BLE001
        check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        return
    check(False, what + " (no error)")


def sha(b):
    return hashlib.sha256(b).hexdigest()


# =========================================================================== DANA (transcription, see the docstring)
class DANA:
    B = 0x08000000
    INDEX = 7
    PAGE = 128
    FLOOR_DROP = 0   # (Dana's 8 sank the bomber into the floor in game: ours is 0, cotm_bomber_art.FLOOR_DROP; the
    #                  rest of his builder is transcribed as it is)
    STEP_WALK, STEP_THROW, STEP_BOMB, STEP_EXPLOSION, STEP_DEATH = 0, 5, 9, 14, 27
    BODY_BOX = (-4, -29, 8, 28)
    BOMB_BOX = (-3, -3, 6, 6)
    BLAST_BOXES = [((44, 52), (-8, -8, 16, 16)),
                   ((56, 65), (-12, -18, 24, 24))]
    SHA1 = 'd661b01eb94186435723ac03344792c11c20c522'

    # ------------------------------------------------------------ skeleton_bomber_art.py
    @staticmethod
    def cotm(rom, check_sha=True):
        if check_sha:
            assert hashlib.sha1(rom).hexdigest() == DANA.SHA1
        B, INDEX, SIZES = DANA.B, DANA.INDEX, tea.DANA.SIZES
        pal_p, lz_p, _, _ = struct.unpack_from('<4I', rom, 0xCDAA8 + INDEX * 16)
        script_p, parts_p, _ = struct.unpack_from('<3I', rom, 0xCD400 + INDEX * 12)
        tiles = tea.DANA._lz77(rom, lz_p - B)
        frames, cur, start, k, q = {}, [], 0, 0, parts_p - B
        while q < script_p - B:
            x, y, t, fl = struct.unpack_from('<hhHH', rom, q); q += 8  # noqa: E702
            cur.append((x, y, t, fl)); k += 1  # noqa: E702
            if fl & 1:
                frames[start] = cur; cur = []; start = k  # noqa: E702
        out = {}
        for start, parts in frames.items():
            px = {}
            for x, y, t, fl in reversed(parts):
                w, h = SIZES[(fl >> 14) & 3][(fl >> 6) & 3]
                for yy in range(h):
                    for xx in range(w):
                        off = ((t & 0x3FF) + (yy // 8) * (w // 8) + xx // 8) * 32 + (yy % 8) * 4 + (xx % 8) // 2
                        v = (tiles[off] >> (4 * (xx % 2))) & 15 if off < len(tiles) else 0
                        if not v:
                            continue
                        sx = w - 1 - xx if fl & 0x10 else xx
                        sy = h - 1 - yy if fl & 0x20 else yy
                        px[(x + sx, y + sy)] = v
            out[start] = [(x, y, v) for (x, y), v in px.items()]
        steps, q = [], script_p - B
        while len(steps) < 40:
            d, f = struct.unpack_from('<HH', rom, q); q += 4  # noqa: E702
            steps.append((d, f))
            if d & 0x8000 and len(steps) > DANA.STEP_DEATH:
                break
        palette = [((v >> 0) & 31, (v >> 5) & 31, (v >> 10) & 31, 0) for v in struct.unpack_from('<16H', rom, pal_p - B)]
        return out, steps, palette

    @staticmethod
    def animation(steps, first):
        out = []
        for d, f in steps[first:]:
            if d & 0x8000:
                break
            out.append((d, f))
        return out

    @staticmethod
    def write(out_dir, name, template, frames, boxes, anims, palette):
        hs = HS
        PAGE = DANA.PAGE
        out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)  # noqa: E702
        opd, col, csr = template
        parts, pages, x0, y0, rowh = [], [[0] * (PAGE * PAGE)], 0, 0, 0
        for pts in frames:
            if not pts:
                parts.append(None); continue  # noqa: E702
            bx = min(p[0] for p in pts); by = min(p[1] for p in pts)  # noqa: E702
            w = max(p[0] for p in pts) - bx + 1; h = max(p[1] for p in pts) - by + 1  # noqa: E702
            if x0 + w > PAGE:
                x0, y0, rowh = 0, y0 + rowh, 0
            if y0 + h > PAGE:
                pages.append([0] * (PAGE * PAGE)); x0, y0, rowh = 0, 0, 0  # noqa: E702
            for x, y, v in pts:
                pages[-1][(y0 + y - by) * PAGE + x0 + x - bx] = v
            parts.append((bx, by, len(pages) - 1, x0, y0, w, h))
            x0 += w; rowh = max(rowh, h)  # noqa: E702
        csr_header, cw, ch, _, extra = hs.read_csr(csr)
        assert (cw, ch) == (PAGE, PAGE) and hs.csr_bits(csr_header) == 4
        names = [f'f_{name}_{k:02d}.csr' for k in range(len(pages))]
        for n, pg in zip(names, pages):
            hs.write_csr(out_dir / n, csr_header, PAGE, PAGE, pg, extra)
        col_header, _ = hs.read_col(col)
        assert hs.col_depth(col_header) == 31, 'expected a 5-bit palette file'
        hs.write_col(out_dir / f'c_{name}.col', col_header, [palette] * 256)
        sp = hs.read_opd(opd)
        tex0 = sp.textures[0]
        sp.textures = [hs.Texture(name=n, w=PAGE, h=PAGE, flag=tex0.flag) for n in names]
        sp.palette = f'c_{name}.col'
        head, part0 = sp.frames[0].head, sp.frames[0].parts[0]
        sp.frames = []
        for part, box in zip(parts, boxes):
            ps_ = []
            if part:
                bx, by, pg, gx, gy, w, h = part
                p = copy.deepcopy(part0)
                p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags = bx, by, pg, gx, gy, w, h, 0
                ps_.append(p)
            else:
                p = copy.deepcopy(part0)
                p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags = 0, 0, 0, PAGE - 1, PAGE - 1, 1, 1, 0
                ps_.append(p)
            sp.frames.append(hs.Frame(head=head, hitboxes=[box] if box else [], parts=ps_))
        tmpl = sp.anims[1] if len(sp.anims) > 1 else sp.anims[0]
        tail = tmpl.steps[0][2]
        sp.anims = [hs.Anim(head=tmpl.head, steps=[[f, t, tail] for f, t in steps]) for steps in anims]
        hs.write_opd(out_dir / f'p_{name}.opd', sp)
        return [f'p_{name}.opd', f'c_{name}.col'] + names

    @staticmethod
    def build_body(rom, fc_dir, out_dir, stem='Cm007', check_sha=True):
        FC = Path(fc_dir)
        frames, steps, palette = DANA.cotm(rom, check_sha)
        anim = DANA.animation
        order = sorted(frames)
        hod = {start: k for k, start in enumerate(order)}
        body = set(f for d, f in anim(steps, DANA.STEP_WALK) + anim(steps, DANA.STEP_THROW) + anim(steps, DANA.STEP_DEATH))
        pix = [[(x, y + DANA.FLOOR_DROP, v) for x, y, v in frames[s]] for s in order]
        BB = DANA.BODY_BOX
        boxes = [(BB[0], BB[1] + DANA.FLOOR_DROP, BB[2], BB[3]) if s in body else None for s in order]
        anims = [[(hod[f], d) for d, f in anim(steps, first)] for first in (DANA.STEP_WALK, DANA.STEP_THROW, DANA.STEP_DEATH)]
        return DANA.write(out_dir, stem, (FC / 'p_FCbat.opd', FC / 'c_FCbat.col', FC / 'f_FCbat.csr'), pix, boxes, anims,
                          palette)

    @staticmethod
    def blast_box(part):
        for (lo, hi), box in DANA.BLAST_BOXES:
            if lo <= part <= hi:
                return box
        return None

    @staticmethod
    def build_shot(rom, legion_dir, out_dir, stem='Cm007s', check_sha=True):
        LEGION = Path(legion_dir)
        frames, steps, palette = DANA.cotm(rom, check_sha)
        bomb, blast = DANA.animation(steps, DANA.STEP_BOMB), DANA.animation(steps, DANA.STEP_EXPLOSION)
        order = [f for _, f in bomb] + [f for _, f in blast]
        pix = [frames[f] for f in order] + [[]]
        boxes = [DANA.BOMB_BOX] * len(bomb) + [DANA.blast_box(f) for _, f in blast] + [None]
        blank = len(pix) - 1
        anims = [[(k, d) for k, (d, _) in enumerate(bomb)],
                 [(len(bomb) + k, d) for k, (d, _) in enumerate(blast)]]
        assert len(anims) == 2
        anims += [[(blank, 60)] for _ in range(128 - len(anims))]
        return DANA.write(out_dir, stem, (LEGION / 'p_region.opd', LEGION / 'c_region.col', LEGION / 'f_rgio_1.csr'),
                          pix, boxes, anims, palette)

    # ------------------------------------------------------------ catacombs_enemies.py
    @staticmethod
    def picture_canvas(rom, index=7):
        img, _ = tea.DANA.render(rom, index, None)       # PICTURE_FRAME.get(7) is None
        DICT_W, DICT_H, DICT_SCALE = 384, 272, 3
        s = max(1, min(DICT_SCALE, (DICT_W - 40) // img.width, (DICT_H - 30) // img.height))
        img = img.resize((img.width * s, img.height * s), Image.NEAREST)
        canvas = Image.new('RGBA', (DICT_W, DICT_H), (0, 0, 0, 0))
        canvas.alpha_composite(img, ((DICT_W - img.width) // 2, (DICT_H - img.height) // 2))
        return canvas


# =========================================================================== helpers

def files_in(folder):
    return {p.name: p.read_bytes() for p in Path(folder).iterdir() if p.is_file()}


def fake_opd(palette, pages, anims_steps):
    """An OPD made from nothing: a palette slot holding `palette`, `pages` page entries, 3 frames, the animations."""
    tex = bytearray(16)
    struct.pack_into(">H", tex, 0, pages)
    for k in range(pages):
        e = bytearray(ss.texture_entry("f_tmpl_%d.csr" % k, 128, 128, 1))
        e[20:24] = b"\x17\x1e\xa8\x80"                     # (garbage after the name, as real ones have)
        tex += e
    fr = bytearray(16)
    struct.pack_into(">H", fr, 0, 3)
    for k in range(3):
        fr += ss.frame_record(bytes(range(40 + k, 85 + k)), [(1, 2, 3, 4)] * k,
                              [(-8, -2, 0, 16 * k, 0, 16, 16, 0x100 * k, b"TAIL%02d" % k)] * (k + 1))
    an = bytearray(16)
    struct.pack_into(">H", an, 0, len(anims_steps))
    for i, steps in enumerate(anims_steps):
        an += ss.anim_record(bytes([65 + i]) * 39, [(f, d, bytes([97 + i + j]) * 17) for j, (f, d) in enumerate(steps)])
    pal_block = bytearray(232)
    pal_block[5] = len(palette)
    pal_block[6:6 + len(palette)] = palette.encode()
    sections = [b"I" * 24, bytes(pal_block), bytes(tex), bytes(fr), bytes(an)]
    head = bytearray(0x24 + 5 * 8 + 4)
    head[0:2] = b"\x03t"
    struct.pack_into(">H", head, 0x18, 5)
    out = bytearray(head)
    table = []
    for s in sections:
        table.append((len(out), len(s)))
        out += s
    struct.pack_into(">I", out, 0x20, len(out))
    for i, (o, n) in enumerate(table):
        struct.pack_into(">II", out, 0x24 + 8 * i, o, n)
    return bytes(out)


def fake_legion():
    col = bytearray(0x20 + 4096 * 4)
    col[0x1F] = 2
    col[0x20:0x40] = bytes(range(32))
    csr = bytearray(ss.CSR_HEADER + 128 * 128 // 2) + b"EXTRA"
    struct.pack_into(">HH", csr, 0x20, 128, 128)
    csr[0x100] = 0x5A
    folder, (o, c, p), _ = ba.LEGION_TEMPLATE
    opd = fake_opd("c_region.col", 6, [[(0, 4)], [(1, 6), (2, 6)], [(2, 3)]])
    return {folder + o: opd, folder + c: bytes(col), folder + p: bytes(csr)}


def write_template(files, folder):
    os.makedirs(folder, exist_ok=True)
    for rel, b in files.items():
        Path(folder, rel.rsplit("/", 1)[1]).write_bytes(b)
    return folder


# The synthetic bomber: frames as lists of part sizes (some multi-part, one 64x64 to need a second page) and Dana's
# step layout (terminators at 4, 8, 13, 26, then the death).
SYN_FRAMES = [[(32, 32), (16, 16)], [(32, 32)], [(16, 32), (8, 8)], [(32, 32)], [(16, 16)],      # walk/throw poses
              [(8, 8)], [(8, 8)], [(8, 16)],                                                    # bomb spin
              [(16, 16)], [(16, 16), (16, 16)], [(32, 32)], [(32, 32), (16, 8)], [(64, 64)],    # explosion
              [(32, 32)], [(16, 16)], [(8, 8)],
              [(32, 32)], [(64, 32)], [(32, 64)], [(16, 16)]]                                   # death, an empty one


def synthetic_rom(seed=11, empty=19):
    """An 8 MB ROM-shaped bytes with enemy 7 laid out as the bomber (multi-part frames, flips, LZ77 tiles, the step
    layout above, with part indices hit by the blast boxes); frame `empty` draws nothing."""
    import random
    rnd = random.Random(seed)
    rom = bytearray(cg.ROM_SIZE)
    rom[0xAC:0xB0] = b"AAME"
    pal, lz, parts = 0x300000, 0x301000, 0x320000
    for i in range(16):
        struct.pack_into("<H", rom, pal + 2 * i, rnd.randrange(0x8000))
    # pad frames with 1-part filler so part indices reach the blast box ranges (44-52, 56-65)
    recs, starts, t = [], [], 0
    sizes = list(SYN_FRAMES)
    plan = []
    for k, fr in enumerate(sizes):
        plan.append((k, fr))
    for k, fr in plan:
        if k == 8:                               # explosion starts at part 44
            while len(recs) < 44:
                recs.append((0, 0, 0, tea.flags_for(8, 8, True)))
        if k == 12:
            while len(recs) < 58:
                recs.append((0, 0, 0, tea.flags_for(8, 8, True)))
        starts.append(len(recs))
        for j, (w, h) in enumerate(fr):
            tile = 1000 if k == empty else t
            recs.append((rnd.randrange(-24, 4), rnd.randrange(-40, 0), tile,
                         tea.flags_for(w, h, j == len(fr) - 1, fx=(k + j) % 3 == 1, fy=(k + j) % 4 == 2)))
            t += w * h // 64
    ntiles = t + 2
    tiles = bytes(rnd.randrange(256) if rnd.random() < 0.7 else 0 for _ in range(ntiles * 32))
    blob = tea.lz77_literal(tiles)
    rom[lz:lz + len(blob)] = blob
    for k, r in enumerate(recs):
        struct.pack_into("<hhHH", rom, parts + 8 * k, *r)
    script = parts + 8 * len(recs)
    s = starts
    steps = ([(10, s[0]), (10, s[1]), (10, s[2]), (10, s[1]), (0x8000, 0)] +          # 0 walk
             [(15, s[3]), (6, s[4]), (15, s[3]), (0x8000, 0)] +                         # 5 throw
             [(4, s[5]), (4, s[6]), (4, s[7]), (4, s[6]), (0x8000, 0)] +                # 9 bomb
             [(4, s[k]) for k in range(8, 16)] + [(4, s[8])] * 4 + [(0x8000, 0)] +      # 14 explosion
             [(8, s[16]), (8, s[17]), (8, s[18]), (8, s[19]), (0x8000, 0)] +            # 27 death
             [(1, 0)] * 4)
    assert len(steps) >= 32
    for k, (d, f) in enumerate(steps):
        struct.pack_into("<HH", rom, script + 4 * k, d, f)
    struct.pack_into("<4I", rom, cg.GFX_TABLE + 16 * 7, cg.BASE + pal, cg.BASE + lz, 0, 0)
    struct.pack_into("<3I", rom, cg.SPRITE_TABLE + 12 * 7, cg.BASE + script, cg.BASE + parts, 0)
    return rom, starts


def ours_all(rom, read_fc, read_legion, checked=True):
    if checked:
        return ba.build(rom, read_fc, read_legion)
    frames, steps, palette = ba._bomber_frames(rom)
    files = {}
    files.update(ba._body_files(ba._Template(read_fc, ba.FC_TEMPLATE), frames, steps, palette, ba.STEM)[0])
    files.update(ba._shot_files(ba._Template(read_legion, ba.LEGION_TEMPLATE), frames, steps, palette,
                                ba.SHOT_STEM)[0])
    return {"sprites": files, "canvas": ba._canvas(cg.enemy_sprite(rom, 7))}


def dana_all(rom, fc_dir, legion_dir, out, check_sha=True):
    DANA.build_body(rom, fc_dir, out, check_sha=check_sha)
    DANA.build_shot(rom, legion_dir, out, check_sha=check_sha)
    return files_in(out)


def compare(dana, ours, what):
    same = sorted(dana) == sorted(ours) and all(dana[n] == ours[n] for n in dana)
    check(same, "%s: %d files byte for byte as Dana's (%s)" % (what, len(dana), ", ".join(sorted(dana))))
    if not same:
        for n in sorted(set(dana) | set(ours)):
            a, b = dana.get(n), ours.get(n)
            if a != b:
                at = next((i for i in range(min(len(a or b""), len(b or b""))) if a[i] != b[i]), None)
                print("       %s: dana %s, ours %s, first difference at %s" %
                      (n, len(a) if a else None, len(b) if b else None, at))


def find_legion_dir():
    cr = tea.gamepaths.detect().get("content_root")
    if not cr:
        return None
    d = os.path.join(cr, tea.CONTENT_SUB, ba.LEGION_PACKAGE, "data", "enemy", "DLL_region")
    return d if all(os.path.isfile(os.path.join(d, n)) for n in ba.LEGION_TEMPLATE[1]) else None


def structure(files, frames, steps, what):
    """Each frame and animation where Dana puts them (read back)."""
    body, shot = ss.OpdDoc(files["p_Cm007.opd"]), ss.OpdDoc(files["p_Cm007s.opd"])
    order = sorted(frames)
    walk = ba.animation(steps, ba.STEP_WALK)
    check(len(body.frames) == len(order) and len(body.anims) == 3 and body.palette == "c_Cm007.col" and
          body.texture_names() == ["f_Cm007_%02d.csr" % k for k in range(len(body.texture_names()))] and
          all(n in files for n in body.texture_names()),
          "%s: body %d frames, 3 animations (walk, throw, death), pages %s, palette c_Cm007.col"
          % (what, len(order), body.texture_names()))
    check([s[:2] for s in ss.anim_steps(body.anims[0])] == [(order.index(f), d) for d, f in walk],
          "%s: body walk = CotM steps 0.. as HoD frames" % what)
    k0 = order.index(walk[0][1])
    cx = frames[walk[0][1]]
    check(ba.FLOOR_DROP == 0 and body.frame_parts(k0)[0][:2] == (cx[0], cx[1]),
          "%s: body frames at CotM's own offsets (feet on the floor: no drop)" % what)
    nb = len(ba.animation(steps, ba.STEP_BOMB))
    nx = len(ba.animation(steps, ba.STEP_EXPLOSION))
    check(len(shot.frames) == nb + nx + 1 and len(shot.anims) == 128 and shot.palette == "c_Cm007s.col" and
          all(n in files for n in shot.texture_names()),
          "%s: shot %d frames (bomb %d, explosion %d, blank), 128 animations, palette c_Cm007s.col"
          % (what, len(shot.frames), nb, nx))
    boxes = [struct.unpack_from(">H", shot.frames[f], 39)[0] for f in range(len(shot.frames))]
    first_box = struct.unpack_from(">hhhh", shot.frames[0], 45)
    check(first_box == ba.BOMB_BOX and all(b == 1 for b in boxes[:nb]) and boxes[-1] == 0 and
          [s[0] for s in ss.anim_steps(shot.anims[2])] == [len(shot.frames) - 1] and
          shot.frame_parts(len(shot.frames) - 1)[0][3:7] == (127, 127, 1, 1),
          "%s: shot bomb box 6x6, a blank last frame (1 px at 127,127) in every padding animation" % what)


# =========================================================================== synthetic

def synthetic(tmp):
    print("-- synthetic")
    rom, starts = synthetic_rom()
    rom = bytes(rom)
    raises(lambda: ba.build(rom, tea.reader({}), tea.reader({})), "build: a changed ROM is refused", "SHA-1")
    frames, steps, palette = ba._bomber_frames(rom)
    check(set(starts) <= set(frames) and len(frames) == len(starts) + 34 + 8 and
          frames[starts[19]] is None and len(steps) == 32,
          "frames keyed by part index (%d frames with the fillers, one empty), 32 steps up to the death's terminator"
          % len(frames))
    if Image is not None:
        dframes, dsteps, dpal = DANA.cotm(rom, check_sha=False)
        same = sorted(dframes) == sorted(frames) and dsteps == steps and dpal == palette
        for s in dframes:
            pts = dframes[s]
            mine = frames[s]
            if not pts:
                same = same and mine is None
                continue
            x, y, w, h, px = mine
            got = sorted((x + i % w, y + i // w, v) for i, v in enumerate(px) if v)
            same = same and got == sorted(pts)
        check(same, "frames, steps and palette as Dana's cotm() (pixels, offsets, crop)")
    fc_sets = [("made-up templates", tea.fake_template(), fake_legion())]
    fc_dir, legion_dir = tea.find_template_dir(), find_legion_dir()
    if fc_dir and legion_dir:
        fc_sets.append(("the player's Bat and Legion", tea.template_from(fc_dir),
                        {ba.LEGION_TEMPLATE[0] + n: Path(legion_dir, n).read_bytes() for n in ba.LEGION_TEMPLATE[1]}))
    for i, (what, fcf, lgf) in enumerate(fc_sets):
        ours = ours_all(rom, tea.reader(fcf), tea.reader(lgf), checked=False)
        if Image is not None:
            fdir = write_template(fcf, os.path.join(tmp, "fc_%d" % i))
            ldir = write_template(lgf, os.path.join(tmp, "lg_%d" % i))
            dana = dana_all(rom, fdir, ldir, os.path.join(tmp, "dana_syn_%d" % i), check_sha=False)
            compare(dana, ours["sprites"], "synthetic ROM, " + what)
            canvas = DANA.picture_canvas(rom)
            check(ours["canvas"] == (384, 272, canvas.tobytes()), "synthetic ROM, %s: Compendium canvas as Dana's" % what)
        structure(ours["sprites"], frames, steps, "synthetic, " + what)
    ours = ours_all(rom, tea.reader(fc_sets[0][1]), tea.reader(fc_sets[0][2]), checked=False)["sprites"]
    check(sum(1 for n in ours if n.startswith("f_Cm007_")) >= 2,
          "a second page when the frames do not fit one (%s)" % ", ".join(sorted(n for n in ours if n.startswith("f_"))))
    # synthetic errors
    bad, _ = synthetic_rom()
    struct.pack_into("<I", bad, cg.SPRITE_TABLE + 12 * 7, cg.BASE + 0x300000)
    raises(lambda: ba._bomber_frames(bytes(bad)), "a script before the parts refused", "do not end at its script")
    bad, st = synthetic_rom()
    script = struct.unpack_from("<I", bad, cg.SPRITE_TABLE + 12 * 7)[0] - cg.BASE
    struct.pack_into("<HH", bad, script + 4 * 9, 0x8000, 0)
    raises(lambda: ba._bomber_frames(bytes(bad)), "an empty bomb animation refused", "bomb animation")
    bad, st = synthetic_rom()
    struct.pack_into("<HH", bad, script + 4 * 0, 10, st[0] + 1)
    raises(lambda: ba._bomber_frames(bytes(bad)), "a step naming a part that starts no frame refused", "starts no frame")
    raises(lambda: ba._Template(tea.reader({}), ba.LEGION_TEMPLATE), "Legion's files missing", "p_region.opd")
    lg = dict(fake_legion())
    rel = ba.LEGION_TEMPLATE[0] + "f_rgio_1.csr"
    c = bytearray(lg[rel]); struct.pack_into(">HH", c, 0x20, 64, 64); lg[rel] = bytes(c)  # noqa: E702
    raises(lambda: ba._Template(tea.reader(lg), ba.LEGION_TEMPLATE), "a 64x64 Legion page refused", "128x128")
    lg = dict(fake_legion())
    rel = ba.LEGION_TEMPLATE[0] + "p_region.opd"
    lg[rel] = fake_opd("c_region.col", 1, [])
    raises(lambda: ba._Template(tea.reader(lg), ba.LEGION_TEMPLATE), "a template with no animation refused",
           "no animation")
    raises(lambda: ba.body_sprite(rom, tea.reader({}), stem="toolong"), "a stem over 6 characters refused", "1 to 6")
    raises(lambda: ba.build(rom, tea.reader({}), tea.reader({}), stem="Cm007", shot_stem="Cm007"),
           "the same stem twice refused", "own stem")
    raises(lambda: ba._body_files(ba._Template(tea.reader(tea.fake_template()), ba.FC_TEMPLATE), frames, steps,
                                  palette, "Cm0077"), "a palette name longer than the Bat's slot refused", "slot")


# =========================================================================== real ROM

def real_rom(tmp):
    print("-- the player's ROM and DLC")
    rom = tea.load_rom()
    if rom is None:
        print("skip: the Circle of the Moon (USA) zip is not here (%s)" % tea.COTM_ZIP)
        return
    fc_dir, legion_dir = tea.find_template_dir(), find_legion_dir()
    if fc_dir is None or legion_dir is None:
        print("skip: the 8-bit DLC's DLL_FCbat or DLC 02's DLL_region folder is not in the game in use")
        return
    check(hashlib.sha1(rom).hexdigest() == cg.COTM_SHA1, "the ROM is Dana's (SHA-1)")
    read_fc = ss.folder_reader(os.path.dirname(os.path.dirname(fc_dir)))
    read_lg = ss.folder_reader(os.path.dirname(os.path.dirname(legion_dir)))
    print("     templates: %s\n                %s" % (fc_dir, legion_dir))
    out = ba.build(rom, read_fc, read_lg)
    rep = out["report"]
    check(all(rep["template_matches"]["fc_bat"].values()) and all(rep["template_matches"]["legion"].values()),
          "the Bat's and Legion's files are the ones recorded (sha256)")
    frames, steps, _ = ba.bomber_frames(rom)
    check(rep["frames"] == 26 and len(rep["shot_frames"]) == 4 + 12, "26 CotM frames; shot: 4 bomb + 12 explosion")
    print("     animations: %s" % rep["animations"])
    if Image is None:
        print("skip: Pillow is not installed (the transcription needs it)")
    else:
        dana = dana_all(rom, fc_dir, legion_dir, os.path.join(tmp, "dana_real"))
        compare(dana, out["sprites"], "the player's ROM")
        canvas = DANA.picture_canvas(rom)
        mine = ba.compendium_canvas(rom)
        check(mine == (384, 272, canvas.tobytes()), "Compendium canvas: Dana's pixels (sha256 %s)" % sha(mine[2]))
        from hodlib import dds
        check(dds.decode(out["picture"]).tobytes() == canvas.tobytes(),
              "Compendium picture decodes back to Dana's canvas")
    for n in sorted(out["sprites"]):
        print("       %-16s %6d bytes  %s" % (n, len(out["sprites"][n]), sha(out["sprites"][n])))
    pic = out["picture"]
    check(len(pic) == 128 + 384 * 272 * 4 and pic[:4] == b"DDS " and
          struct.unpack_from("<II", pic, 12) == (272, 384), "Compendium picture: 384x272 32-bit ARGB .dds")
    structure(out["sprites"], frames, steps, "the player's ROM")
    shot = ss.OpdDoc(out["sprites"]["p_Cm007s.opd"])
    blast = ba.animation(steps, ba.STEP_EXPLOSION)
    got = [struct.unpack_from(">hhhh", shot.frames[4 + k], 45) if struct.unpack_from(">H", shot.frames[4 + k], 39)[0]
           else None for k in range(len(blast))]
    check(got == [ba.blast_box(f) for _, f in blast] and got[0] == (-8, -8, 16, 16) and (-12, -18, 24, 24) in got
          and got[-1] is None, "explosion boxes grow 16x16 -> 24x24, none at the end: %s" % got)
    check(ba.body_sprite(rom, read_fc) == {n: out["sprites"][n] for n in rep["body"]} and
          ba.shot_sprite(rom, read_lg) == {n: out["sprites"][n] for n in rep["shot"]} and
          ba.compendium_picture(rom) == pic, "body_sprite, shot_sprite and compendium_picture give build()'s files")


def main():
    tmp = tempfile.mkdtemp(prefix="cotm_bomber_art_")
    try:
        synthetic(tmp)
        real_rom(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
