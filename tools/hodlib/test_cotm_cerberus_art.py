"""Cerberus's art (hodlib/cotm_cerberus_art.py), byte for byte against Dana's own builder.

Dana's tools are never run (CVHDmods rule: read, never execute). CERB below is a line-for-line transcription of
work/cvhdmods_dl/x/CVHDmods-main/mods/catacombs/tools/cerberus_art.py (its final layout: sheet_frames, palette_sets,
draw, rotated, pose, poses, blocks, hitboxes, build, shot_frames, build_shots, picture) and of
catacombs_enemies.picture_canvas (the Compendium canvas; its DXT1 writer left out: ours writes the picture as Enemy
Maker portraits). Its helpers come from test_cotm_enemy_art.DANA (poison_worm_art's SIZES, _lz77, explosion_frames)
and test_ooe_glyphs.DANA (hodsprite.py). The only other changes: paths are parameters (the ROM is passed in;
nathan_paths.cotm_rom and hodpaths are not used), the previews are left out, and the prints are dropped. The
transcription uses Pillow as Dana's tools do (the picture); without it the comparisons are skipped. The converter uses
neither.

  .venv/Scripts/python.exe -I tools/hodlib/test_cotm_cerberus_art.py
Synthetic checks always; with Legion's DLL_region folder (official DLC 02) in the game in use (gamepaths.detect(),
paths.json) and the player's "Castlevania - Circle of the Moon (USA).zip" in the checkout's root, the ROM checks.
Nothing is written but a temp folder; the ROM and the game's files are only read.
"""
import copy
import hashlib
import math
import os
import random
import shutil
import struct
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from hodlib import cotm_cerberus_art as ca, cotm_enemy_art as ea, cotm_gfx as cg, gamepaths, sotn_sprites as ss  # noqa: E402,E501
import test_cotm_enemy_art as te  # noqa: E402

Image = te.Image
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


# =========================================================================== CERB (transcription, see the docstring)
class CERB:
    B = 0x08000000
    PARTS, SCRIPT, TILES, PALETTES = 0x083C72AC, 0x083C7784, 0x083C782C, 0x083C6A04
    BANK9_REMAP = {3: 8, 4: 11, 5: 13, 6: 14, 7: 15}
    STEM = 'Cm068'
    BLOCK = 32
    PAGE = 128
    BODY_ANIMS = 128
    HEAD_AT = {8: (26, -42), 9: (23, -42), 10: (8, -23), 24: (12, -38)}
    HEAD_DEFAULT = (20, -38)
    TAIL_REST = 17
    HEAD_CLOSED, HEAD_OPEN, HEAD_RAISED, HEAD_UP = 18, 19, 20, 21
    TORSO, HAUNCH = 22, 23
    OVERLAYS = {10: [(HAUNCH, 32, -32, 0x800), (TORSO, 0, -24, 0x800)],
                24: [(HAUNCH, 28, -36, -0x400), (TORSO, 0, -36, -0x400)]}
    HEAD_ANGLES = [0x2400 - 0x200 * k for k in range(31)]
    WALK_TICKS = [16, 10, 10, 12, 16, 10, 10, 12]

    @staticmethod
    def sheet_frames(rom):
        B = CERB.B
        frames, cur, q = [], [], CERB.PARTS - B
        while q < CERB.SCRIPT - B:
            x, y, t, fl = struct.unpack_from('<hhHH', rom, q); q += 8  # noqa: E702
            cur.append((x, y, t, fl))
            if fl & 1:
                frames.append(cur); cur = []  # noqa: E702
        return frames

    @staticmethod
    def palette_sets(rom):
        B = CERB.B
        out = []
        for s in range(3):
            b8 = struct.unpack_from('<16H', rom, CERB.PALETTES - B + 0x80 * s)
            b9 = struct.unpack_from('<16H', rom, CERB.PALETTES - B + 0x80 * s + 0x20)
            merged = list(b8)
            for src, dst in CERB.BANK9_REMAP.items():
                merged[dst] = b9[src]
            out.append([((v >> 0) & 31, (v >> 5) & 31, (v >> 10) & 31, 0) for v in merged])
        return out

    @staticmethod
    def draw(rom, frames, index, canvas, ox, oy, mirror=False):
        B, SIZES = CERB.B, te.DANA.SIZES
        for x, y, t, fl in reversed(frames[index]):
            w, h = SIZES[(fl >> 14) & 3][(fl >> 6) & 3]
            bank, tile = t >> 12, t & 0x3FF
            for yy in range(h):
                for xx in range(w):
                    off = CERB.TILES - B + (tile + (yy // 8) * (w // 8) + xx // 8) * 32 + (yy % 8) * 4 + (xx % 8) // 2
                    v = (rom[off] >> (4 * (xx % 2))) & 15
                    if not v:
                        continue
                    if bank == 9:
                        v = CERB.BANK9_REMAP.get(v, v)
                    px = (w - 1 - xx) if fl & 0x10 else xx
                    py = (h - 1 - yy) if fl & 0x20 else yy
                    X = x + px
                    canvas[(ox + (-X - 1 if mirror else X), oy + y + py)] = v

    @staticmethod
    def rotated(rom, frames, index, angle):
        src = {}
        CERB.draw(rom, frames, index, src, 0, 0)
        if not angle:
            return src
        a = angle / 0x10000 * 2 * math.pi
        c, s = math.cos(a), math.sin(a)
        xs = [p[0] for p in src]; ys = [p[1] for p in src]  # noqa: E702
        r = int(max(map(abs, xs + ys))) + 4
        out = {}
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                sx = c * (x + 0.5) - s * (y + 0.5)
                sy = s * (x + 0.5) + c * (y + 0.5)
                v = src.get((math.floor(sx), math.floor(sy)))
                if v:
                    out[(x, y)] = v
        return out

    @staticmethod
    def pose(rom, frames, body, head=18, head_angle=0, tail=True):
        canvas = {}
        if tail and body != 24:
            CERB.draw(rom, frames, CERB.TAIL_REST, canvas, 0, 0)
        CERB.draw(rom, frames, body, canvas, 0, 0)
        for fr, dx, dy, ang in CERB.OVERLAYS.get(body, []):
            for (x, y), v in CERB.rotated(rom, frames, fr, ang).items():
                canvas[(x + dx, y + dy)] = v
        hx, hy = CERB.HEAD_AT.get(body, CERB.HEAD_DEFAULT)
        hx = -hx
        for (x, y), v in CERB.rotated(rom, frames, head, head_angle).items():
            canvas[(x + hx, y + hy)] = v
        return canvas

    @staticmethod
    def poses(rom):
        frames = CERB.sheet_frames(rom)
        out, anims = [], []

        def add(name, **kw):
            out.append((name, CERB.pose(rom, frames, **kw)))
            return len(out) - 1
        HEAD_OPEN, HEAD_RAISED, HEAD_UP, HEAD_CLOSED = CERB.HEAD_OPEN, CERB.HEAD_RAISED, CERB.HEAD_UP, CERB.HEAD_CLOSED
        walk = [add(f'walk{k}', body=k) for k in range(8)]
        walk_open = [add(f'walk{k}_open', body=k, head=HEAD_OPEN) for k in range(8)]
        raised = add('rear_raised', body=8, head=HEAD_RAISED)
        up = add('rear_up', body=9, head=HEAD_UP)
        crouch = add('crouch', body=10)
        crouch_open = add('crouch_open', body=10, head=HEAD_OPEN)
        leap = add('leap', body=24, head=HEAD_OPEN)
        lowered = add('lowered', body=25)
        aim_open = [add(f'aim_open_{a & 0xFFFF:04x}', body=25, head=HEAD_OPEN, head_angle=a) for a in CERB.HEAD_ANGLES]
        aim_closed = [add(f'aim_closed_{a & 0xFFFF:04x}', body=25, head=HEAD_CLOSED, head_angle=a)
                      for a in CERB.HEAD_ANGLES]
        anims.append(('walk', list(zip(walk, CERB.WALK_TICKS))))
        anims.append(('walk_open', list(zip(walk_open, CERB.WALK_TICKS))))
        anims.append(('stand', [(walk[0], 60)]))
        anims.append(('rear', [(walk[0], 10), (raised, 13), (up, 20), (raised, 13), (walk[0], 10)]))
        anims.append(('crouch', [(crouch, 60)]))
        anims.append(('crouch_open', [(crouch_open, 60)]))
        anims.append(('leap', [(leap, 60)]))
        anims.append(('lowered', [(lowered, 60)]))
        anims += [(f'aim_open_{k}', [(f, 60)]) for k, f in enumerate(aim_open)]
        anims += [(f'aim_closed_{k}', [(f, 60)]) for k, f in enumerate(aim_closed)]
        anims += [(f'walk_frame{k}', [(f, 60)]) for k, f in enumerate(walk)]
        anims += [(f'walk_open_frame{k}', [(f, 60)]) for k, f in enumerate(walk_open)]
        return out, anims

    @staticmethod
    def blocks(canvas):
        BLOCK = CERB.BLOCK
        out = {}
        for (x, y), v in canvas.items():
            bx, by = x // BLOCK, y // BLOCK
            cell = out.setdefault((bx, by), [0] * (BLOCK * BLOCK))
            cell[(y - by * BLOCK) * BLOCK + (x - bx * BLOCK)] = v
        return {k: tuple(v) for k, v in out.items()}

    @staticmethod
    def hitboxes(canvas):
        xs = [p[0] for p in canvas]; ys = [p[1] for p in canvas]  # noqa: E702
        x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
        return [(x0 + 6, y0 + 4, max(x1 - x0 - 12, 4), max(y1 - y0 - 6, 4))]

    @staticmethod
    def build(rom, TEMPLATE, out_dir):
        hs, BLOCK, PAGE, STEM = te.HS, CERB.BLOCK, CERB.PAGE, CERB.STEM
        TEMPLATE = Path(TEMPLATE)
        frames, anims = CERB.poses(rom)
        unique, placed = {}, []
        for name, canvas in frames:
            parts = []
            for (bx, by), px in sorted(CERB.blocks(canvas).items()):
                if px not in unique:
                    n = len(unique)
                    unique[px] = (n // 16, (n % 4) * BLOCK, (n // 4 % 4) * BLOCK)
                parts.append((bx * BLOCK, by * BLOCK, *unique[px]))
            placed.append((parts, CERB.hitboxes(canvas)))
        empty = tuple([0] * (BLOCK * BLOCK))
        if empty not in unique:
            n = len(unique)
            unique[empty] = (n // 16, (n % 4) * BLOCK, (n // 4 % 4) * BLOCK)
        pages = (len(unique) + 15) // 16
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        csr_header, w, h, _, extra = hs.read_csr(TEMPLATE / 'f_rgio_1.csr')
        assert (w, h) == (PAGE, PAGE) and hs.csr_bits(csr_header) == 4
        page_px = [[0] * (PAGE * PAGE) for _ in range(pages)]
        for px, (pg, gx, gy) in unique.items():
            for r in range(BLOCK):
                page_px[pg][(gy + r) * PAGE + gx:(gy + r) * PAGE + gx + BLOCK] = px[r * BLOCK:(r + 1) * BLOCK]
        names = [f'f_{STEM}_{k:02d}.csr' for k in range(pages)]
        for name, px in zip(names, page_px):
            hs.write_csr(out_dir / name, csr_header, PAGE, PAGE, px, extra)
        col_header, _ = hs.read_col(TEMPLATE / 'c_region.col')
        sets = CERB.palette_sets(rom)
        hs.write_col(out_dir / f'c_{STEM}.col', col_header, sets + [sets[0]] * (256 - len(sets)))
        sp = hs.read_opd(TEMPLATE / 'p_region.opd')
        tex0 = sp.textures[0]
        sp.textures = [hs.Texture(name=n, w=PAGE, h=PAGE, flag=tex0.flag) for n in names]
        sp.palette = f'c_{STEM}.col'
        head, part0 = sp.frames[0].head, sp.frames[0].parts[0]
        sp.frames = []
        for parts, boxes in placed:
            ps_ = []
            for x, y, pg, gx, gy in parts:
                p = copy.deepcopy(part0)
                p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags = x, y, pg, gx, gy, BLOCK, BLOCK, 0
                ps_.append(p)
            sp.frames.append(hs.Frame(head=head, hitboxes=boxes, parts=ps_))
        p = copy.deepcopy(part0)
        pg, gx, gy = unique[empty]
        p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags = 0, 0, pg, gx, gy, BLOCK, BLOCK, 0
        sp.frames.append(hs.Frame(head=head, hitboxes=[], parts=[p]))
        blank = len(sp.frames) - 1
        tmpl = sp.anims[1]
        tail = tmpl.steps[0][2]
        sp.anims = [hs.Anim(head=tmpl.head, steps=[[f, t, tail] for f, t in steps]) for _, steps in anims]
        sp.anims += [hs.Anim(head=tmpl.head, steps=[[blank, 60, tail]]) for _ in range(CERB.BODY_ANIMS - len(sp.anims))]
        hs.write_opd(out_dir / f'p_{STEM}.opd', sp)
        return [f'p_{STEM}.opd', f'c_{STEM}.col'] + names

    SHOT_ROW = 68
    SHOT_TILES = 0x083CE604
    BEAM_TILES, BEAM_PALETTE = 0x083C71A4, 0x083C6B84
    BEAM_MAPS = {3: 0x083C6BA4, 2: 0x083C6DA4, 1: 0x083C6FA4}
    BEAM_PIECE = 64
    ORB_SCALES = [0.5, 0.75, 1.0, 1.33, 1.6, 2.0]
    SHOT_ANIM = {'small': 0, 'small_fade': 6, 'orb': 12, 'flare': 13, 'puff': 14, 'flash': 15,
                 'bolt': 16, 'beam_hit': 20, 'beam': 21, 'explosion': 24, 'blank': 25}

    @staticmethod
    def shot_frames(rom):
        B, SIZES = CERB.B, te.DANA.SIZES
        _lz77 = te.DANA._lz77
        tiles = _lz77(rom, CERB.SHOT_TILES - B)
        script_p, parts_p, _ = struct.unpack_from('<3I', rom, 0xCD400 + CERB.SHOT_ROW * 12)
        frames, cur, q = [], [], parts_p - B
        while q < script_p - B:
            r = struct.unpack_from('<hhHH', rom, q); q += 8  # noqa: E702
            cur.append(r)
            if r[3] & 1:
                frames.append(cur); cur = []  # noqa: E702
        bank_pal = {8: 0, 10: 1, 11: 2}

        def pix(index):
            out = []
            for x, y, t, fl in frames[index]:
                w, h = SIZES[(fl >> 14) & 3][(fl >> 6) & 3]
                tile, pal = (t & 0x3FF) - 192, bank_pal[t >> 12]
                for yy in range(h):
                    for xx in range(w):
                        off = (tile + (yy // 8) * (w // 8) + xx // 8) * 32 + (yy % 8) * 4 + (xx % 8) // 2
                        v = (tiles[off] >> (4 * (xx % 2))) & 15
                        if v:
                            px = (w - 1 - xx) if fl & 0x10 else xx
                            py = (h - 1 - yy) if fl & 0x20 else yy
                            out.append((x + px, y + py, v, pal))
            return out

        def scaled(px, s):
            src = {(x, y): (v, p) for x, y, v, p in px}
            r = int(max(max(abs(x), abs(y)) for x, y, _, _ in px) * s) + 2
            out = []
            for y in range(-r, r):
                for x in range(-r, r):
                    hit = src.get((math.floor((x + .5) / s), math.floor((y + .5) / s)))
                    if hit:
                        out.append((x, y, *hit))
            return out

        out = {}
        for k, sc in enumerate(CERB.ORB_SCALES):
            out[f'small{k}'] = scaled(pix(0), sc)
        out['orb'] = pix(1)
        out['flare0'], out['flare1'] = pix(2), pix(3)
        out['puff'] = pix(4)
        out['flash0'], out['flash1'] = pix(5), pix(6)
        for k in range(4):
            out[f'bolt{k}'] = pix(7 + k)
        btiles = _lz77(rom, CERB.BEAM_TILES - B)
        for mode, mp in CERB.BEAM_MAPS.items():
            col = []
            for row in range(2):
                t = rom[mp - B + row * 0x80 + 1] - 0x80
                for yy in range(8):
                    col.append([btiles[t * 64 + yy * 8 + xx] for xx in range(8)])
            rows = [y for y in range(16) if any(col[y])]
            mid = (rows[0] + rows[-1] + 1) // 2
            out[f'long{mode}'] = [(x, y - mid, col[y][x % 8] - 0xC0 + 1, 3)
                                  for y in range(16) for x in range(CERB.BEAM_PIECE) if col[y][x % 8]]
        out['empty'] = [(0, 0, 0, 0)]
        expl, _ = te.DANA.explosion_frames(rom)
        for k, (x0, y0, w, h, img) in enumerate(expl):
            out[f'expl{k}'] = [(x0 + c, y0 + r, img[r * w + c], 4) for r in range(h) for c in range(w) if img[r * w + c]]
        return out

    @staticmethod
    def build_shots(rom, TEMPLATE, out_dir, name):
        hs, PAGE, B = te.HS, CERB.PAGE, CERB.B
        TEMPLATE = Path(TEMPLATE)
        px = CERB.shot_frames(rom)
        order, boxes = [], []

        def frame(key, box=None):
            order.append(key); boxes.append([box] if box else [])  # noqa: E702
            return len(order) - 1

        small = [frame(f'small{k}', (-int(7 * s), -int(7 * s), int(14 * s), int(14 * s)) if s >= 1 else None)
                 for k, s in enumerate(CERB.ORB_SCALES)]
        fade = [frame(f'small{k}') for k in range(len(CERB.ORB_SCALES))]
        orb = frame('orb', (-7, -7, 14, 14))
        flare = [frame('flare0', (-7, -7, 14, 14)), frame('flare1', (-7, -7, 14, 14))]
        puff = frame('puff')
        flash = [frame('flash0'), frame('flash1')]
        bolt = [frame(f'bolt{k}', (-2, -15, 4, 30)) for k in range(4)]
        beam_hit = frame('empty', (-6, -6, 12, 12))
        beam = [frame(f'long{m}') for m in (3, 2, 1)]
        blank = frame('empty')
        anims = [[(f, 60)] for f in small] + [[(f, 60)] for f in fade] + [[(orb, 60)]]
        anims += [[(flare[0], 2), (flare[1], 2)], [(puff, 60)], [(flash[0], 5), (flash[1], 5)]]
        anims += [[(f, 60)] for f in bolt]
        anims += [[(beam_hit, 60)]] + [[(f, 60)] for f in beam]
        expl = [frame(f'expl{k}') for k in range(len(te.DANA.EXPLOSION_STEPS))]
        anims += [[(f, t) for f, (_, t) in zip(expl, te.DANA.EXPLOSION_STEPS)]]
        assert len(anims) == CERB.SHOT_ANIM['blank']
        anims += [[(blank, 60)] for _ in range(128 - len(anims))]
        parts, page_px, x0, y0, rowh = [], [[0] * (PAGE * PAGE)], 0, 0, 0
        for key in order:
            pts = px[key] if key else []
            sub = []
            if pts:
                xs = [p[0] for p in pts]; ys = [p[1] for p in pts]  # noqa: E702
                bx, by = min(xs), min(ys)
                w, h = max(xs) - bx + 1, max(ys) - by + 1
                for pal in sorted({p[3] for p in pts}):
                    if x0 + w > PAGE:
                        x0, y0, rowh = 0, y0 + rowh, 0
                    if y0 + h > PAGE:
                        page_px.append([0] * (PAGE * PAGE)); x0, y0, rowh = 0, 0, 0  # noqa: E702
                    for x, y, v, p in pts:
                        if p == pal:
                            page_px[-1][(y0 + y - by) * PAGE + x0 + x - bx] = v
                    sub.append((bx, by, len(page_px) - 1, x0, y0, w, h, pal))
                    x0 += w; rowh = max(rowh, h)  # noqa: E702
            parts.append(sub)
        out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)  # noqa: E702
        csr_header, w, h, _, extra = hs.read_csr(TEMPLATE / 'f_rgio_1.csr')
        names = [f'f_{name}_{k:02d}.csr' for k in range(len(page_px))]
        for n, pg in zip(names, page_px):
            hs.write_csr(out_dir / n, csr_header, PAGE, PAGE, pg, extra)

        def pal16(addr):
            return [((v >> 0) & 31, (v >> 5) & 31, (v >> 10) & 31, 0) for v in struct.unpack_from('<16H', rom, addr - B)]

        beam_pal = [(0, 0, 0, 0)] + pal16(CERB.BEAM_PALETTE)[:4] + [(0, 0, 0, 0)] * 11
        orb_set = CERB.PALETTES + 0x80 * 2
        _, expl_pal = te.DANA.explosion_frames(rom)
        pals = [pal16(orb_set), pal16(orb_set + 0x40), pal16(orb_set + 0x60), beam_pal, list(expl_pal)]
        col_header, _ = hs.read_col(TEMPLATE / 'c_region.col')
        hs.write_col(out_dir / f'c_{name}.col', col_header, pals + [pals[0]] * (256 - len(pals)))
        sp = hs.read_opd(TEMPLATE / 'p_region.opd')
        tex0 = sp.textures[0]
        sp.textures = [hs.Texture(name=n, w=PAGE, h=PAGE, flag=tex0.flag) for n in names]
        sp.palette = f'c_{name}.col'
        head, part0 = sp.frames[0].head, sp.frames[0].parts[0]
        sp.frames = []
        for i, sub in enumerate(parts):
            ps_ = []
            for bx, by, pg, gx, gy, w_, h_, pal in sub:
                p = copy.deepcopy(part0)
                p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags = bx, by, pg, gx, gy, w_, h_, pal << 8
                ps_.append(p)
            sp.frames.append(hs.Frame(head=head, hitboxes=boxes[i], parts=ps_))
        tmpl = sp.anims[1]
        tail = tmpl.steps[0][2]
        sp.anims = [hs.Anim(head=tmpl.head, steps=[[f, t, tail] for f, t in steps]) for steps in anims]
        hs.write_opd(out_dir / f'p_{name}.opd', sp)
        return [f'p_{name}.opd', f'c_{name}.col'] + names

    @staticmethod
    def picture(rom):
        canvas = CERB.pose(rom, CERB.sheet_frames(rom), 0)
        pal = CERB.palette_sets(rom)[0]
        xs = [p[0] for p in canvas]; ys = [p[1] for p in canvas]  # noqa: E702
        img = Image.new('RGBA', (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1), (0, 0, 0, 0))
        for (x, y), v in canvas.items():
            r, g, b, _ = pal[v]
            img.putpixel((x - min(xs), y - min(ys)), (r * 255 // 31, g * 255 // 31, b * 255 // 31, 255))
        return img

    DICT_W, DICT_H, DICT_SCALE = 384, 272, 3

    @staticmethod
    def picture_canvas(rom):
        """catacombs_enemies.picture_canvas(68)."""
        img = CERB.picture(rom)
        s = max(1, min(CERB.DICT_SCALE, (CERB.DICT_W - 40) // img.width, (CERB.DICT_H - 30) // img.height))
        img = img.resize((img.width * s, img.height * s), Image.NEAREST)
        canvas = Image.new('RGBA', (CERB.DICT_W, CERB.DICT_H), (0, 0, 0, 0))
        canvas.alpha_composite(img, ((CERB.DICT_W - img.width) // 2, (CERB.DICT_H - img.height) // 2))
        return canvas


# =========================================================================== helpers

def files_in(folder):
    return {p.name: p.read_bytes() for p in Path(folder).iterdir() if p.is_file()}


def dana_all(rom, template_dir, out):
    """Dana's chain as cerberus_module.py and cerberus_shot.py call it: both sprites into DLL_Cm068/."""
    CERB.build(rom, template_dir, out)
    CERB.build_shots(rom, template_dir, out, "Cm068s")
    return files_in(out)


def ours_all(rom, read, checked=True):
    """Our files; checked=False uses the internals (synthetic ROMs fail the SHA-1 check)."""
    if checked:
        return ca.build(rom, read)
    tpl = ca._Template(read)
    sheet = ca._Sheet(rom)
    boom, boom_palette = ea._explosion_frames(rom)
    files = dict(ca._body_files(tpl, sheet, rom, ca.STEM)[0])
    files.update(ca._shot_files(tpl, rom, boom, boom_palette, ca.SHOT_NAME)[0])
    return {"sprites": files, "canvas": ca._canvas(sheet, rom)}


def compare(dana, ours, what):
    same = sorted(dana) == sorted(ours) and all(dana[n] == ours[n] for n in dana)
    check(same, "%s: %d files byte for byte as Dana's" % (what, len(dana)))
    if not same:
        for n in sorted(set(dana) | set(ours)):
            a, b = dana.get(n), ours.get(n)
            if a != b:
                at = next((i for i in range(min(len(a or b""), len(b or b""))) if a[i] != b[i]), None)
                print("       %s: dana %s, ours %s, first difference at %s" %
                      (n, len(a) if a else None, len(b) if b else None, at))


# --------------------------------------------------------------------------- the synthetic ROM

SHOT_PARTS, SHOT_SCRIPT = 0x240000, 0x240400
BODY_TILES_N, SHOT_TILES_N = 300, 48


def body_records(rnd):
    """155 part records (Dana's block size) over 26 frames: 25 of 6 parts, then 5; the head frames 18-21 on banks
    8 and 9, the rest on bank 8 with a bank-9 part now and then; flips mixed."""
    sizes = [(8, 8), (16, 16), (16, 8), (8, 16), (32, 16), (16, 32), (32, 32)]
    recs = []
    for f in range(26):
        n = 6 if f < 25 else 5
        for k in range(n):
            w, h = rnd.choice(sizes)
            tile = rnd.randrange(BODY_TILES_N - w * h // 64)
            bank = 9 if (18 <= f <= 21 and k % 2) or rnd.random() < 0.05 else 8
            recs.append((rnd.randrange(-40, 16), rnd.randrange(-64, -8), (bank << 12) | tile,
                         te.flags_for(w, h, k == n - 1, fx=rnd.random() < 0.3, fy=rnd.random() < 0.2)))
    assert len(recs) == (ca.SCRIPT - ca.PARTS) // 8
    return recs


def synthetic_rom(seed=11, body=None, shot=None, beam_map=None, beam_tiles=None):
    rnd = random.Random(seed)
    rom = te.synthetic_rom(seed=seed)                  # (explosion sheet, worm and enemy 3)
    for i in range(0x180 + 0x20):                     # 3 colour sets of 4 banks, then the beam's palette
        rom[ca.PALETTES + i] = rnd.randrange(256)
    for k, r in enumerate(body or body_records(rnd)):
        struct.pack_into("<hhHH", rom, ca.PARTS + 8 * k, *r)
    for i in range(BODY_TILES_N * 32):
        rom[ca.TILES + i] = rnd.randrange(256) if rnd.random() < 0.8 else 0
    # the beam: tiles 0 and 1 striped with colours 0xC0-0xC3 (rows 0-1 and 14-15 blank), tile 2 all blank
    if beam_tiles is None:
        beam_tiles = bytearray(3 * 64)
        for t in range(2):
            for y in range(8):
                for x in range(8):
                    if not (t == 0 and y < 2) and not (t == 1 and y >= 6):
                        beam_tiles[t * 64 + y * 8 + x] = 0xC0 + (x + y + t) % 4
    blob = te.lz77_literal(bytes(beam_tiles))
    assert ca.BEAM_TILES + len(blob) <= ca.PARTS
    rom[ca.BEAM_TILES:ca.BEAM_TILES + len(blob)] = blob
    for mode, mp in ca.BEAM_MAPS.items():
        rows = (beam_map or {}).get(mode, (0x80, 0x81))
        rom[mp + 1], rom[mp + 0x81] = rows
    # the shot row (enemy 68): 12 frames of 1-2 parts on banks 8 / 10 / 11, tiles from 192
    tiles = bytes(rnd.randrange(256) for _ in range(SHOT_TILES_N * 32))
    blob = te.lz77_with_refs(tiles[:64] * 2 + tiles[128:])
    rom[ca.SHOT_TILES:ca.SHOT_TILES + len(blob)] = blob
    recs = shot or []
    if not recs:
        for f in range(12):
            n = 1 + f % 2
            for k in range(n):
                w, h = rnd.choice([(8, 8), (16, 16), (8, 32), (16, 8)])
                recs.append((rnd.randrange(-12, 4), rnd.randrange(-16, 4),
                             (rnd.choice([8, 10, 11]) << 12) | (192 + rnd.randrange(SHOT_TILES_N - w * h // 64)),
                             te.flags_for(w, h, k == n - 1, fx=k == 1, fy=f == 3)))
    for k, r in enumerate(recs):
        struct.pack_into("<hhHH", rom, SHOT_PARTS + 8 * k, *r)
    struct.pack_into("<3I", rom, cg.SPRITE_TABLE + 12 * ca.CERBERUS, cg.BASE + SHOT_PARTS + 8 * len(recs),
                     cg.BASE + SHOT_PARTS, 0)
    return rom


def fake_template():
    """A Legion-shaped template made from nothing (for the synthetic checks without a game): a 5-bit COL, a 128x128
    4-bit page and an OPD of 3 frames, 2 pages and 2 animations, its palette slot 12 characters."""
    col = bytearray(0x20 + 4096 * 4)
    col[0x1F] = 2
    csr = bytearray(ss.CSR_HEADER + 128 * 128 // 2)
    struct.pack_into(">HH", csr, 0x20, 128, 128)
    tex = bytearray(16)
    struct.pack_into(">H", tex, 0, 2)
    tex += ss.texture_entry("f_rgio_1.CSR", 128, 128, 1) + ss.texture_entry("f_rgio_2.CSR", 128, 128, 1)
    fr = bytearray(16)
    struct.pack_into(">H", fr, 0, 3)
    for k in range(3):
        fr += ss.frame_record(bytes(range(60, 105)), [(1, 2, 3, 4)] * k,
                              [(-24, -28, 8, 0, 0, 48, 56, 0, b"LEG%03d" % k)])
    an = bytearray(16)
    struct.pack_into(">H", an, 0, 2)
    an += ss.anim_record(b"A" * 39, [(0, 8, b"t" * 17)])
    an += ss.anim_record(b"R" * 39, [(1, 7, b"u" * 17), (2, 7, b"v" * 17)])
    pal_block = bytearray(232)
    pal_block[5] = 12
    pal_block[6:18] = b"c_region.col"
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
    f = ca.TEMPLATE_FOLDER
    return {f + "p_region.opd": bytes(out), f + "c_region.col": bytes(col), f + "f_rgio_1.csr": bytes(csr)}


def find_template_dir():
    """Legion's DLL_region folder (official DLC 02) of the game in use (read only)."""
    cr = gamepaths.detect().get("content_root")
    if not cr:
        return None
    d = os.path.join(cr, te.CONTENT_SUB, ca.TEMPLATE_PACKAGE, "data", "enemy", "DLL_region")
    return d if all(os.path.isfile(os.path.join(d, n)) for n in ca.TEMPLATE_FILES) else None


def template_from(folder):
    return {ca.TEMPLATE_FOLDER + n: (Path(folder) / n).read_bytes() for n in ca.TEMPLATE_FILES}


def write_template(files, folder):
    os.makedirs(folder, exist_ok=True)
    for rel, b in files.items():
        Path(folder, rel.rsplit("/", 1)[1]).write_bytes(b)
    return folder


def layout_checks(files, stem, shot, what):
    """Each frame and animation where Dana puts it (read back)."""
    body = ss.OpdDoc(files["p_%s.opd" % stem])
    sh = ss.OpdDoc(files["p_%s.opd" % shot])
    pages = sorted(n for n in files if n.startswith("f_%s_" % stem))
    check(len(body.frames) == 85 and len(body.anims) == 128 and body.palette == "c_%s.col" % stem and
          body.texture_names() == pages, "%s: body 84 poses + a blank frame, 128 animations, its %d pages" %
          (what, len(pages)))
    steps = [[s[:2] for s in ss.anim_steps(a)] for a in body.anims]
    check(steps[0] == list(zip(range(8), ca.WALK_TICKS)) and steps[1] == list(zip(range(8, 16), ca.WALK_TICKS)) and
          steps[3] == [(0, 10), (16, 13), (17, 20), (16, 13), (0, 10)] and steps[8] == [(22, 60)] and
          steps[38] == [(52, 60)] and steps[39] == [(53, 60)] and steps[69] == [(83, 60)] and
          steps[70] == [(0, 60)] and steps[85] == [(15, 60)] and all(s == [(84, 60)] for s in steps[86:]),
          "%s: body animations (walk, rear, aim 8-38 / 39-69, walk frames 70-85, blanks)" % what)
    parts = body.frame_parts(84)
    check(len(parts) == 1 and struct.unpack_from(">H", body.frames[84], 39)[0] == 0 and
          all(p[0] % 32 == 0 and p[1] % 32 == 0 and p[5:8] == (32, 32, 0) for f in range(84)
              for p in body.frame_parts(f)), "%s: 32 px blocks on the feet grid; the blank frame has one, no box" % what)
    col = files["c_%s.col" % stem]
    check(len(col) == 0x20 + 4096 * 4 and col[0x20 + 3 * 64:0x20 + 4 * 64] == col[0x20:0x20 + 64],
          "%s: body palettes: 3 sets, then set 0" % what)
    check(len(sh.frames) == 27 + len(ea.EXPLOSION_STEPS) and len(sh.anims) == 128 and
          sh.palette == "c_%s.col" % shot, "%s: shots: 33 frames, 128 animations, c_%s.col" % (what, shot))
    ss_ = [[s[:2] for s in ss.anim_steps(a)] for a in sh.anims]
    check(ss_[ca.SHOT_ANIM["beam"]] == [(23, 60)] and ss_[ca.SHOT_ANIM["flare"]] == [(13, 2), (14, 2)] and
          ss_[ca.SHOT_ANIM["explosion"]] == [(27 + k, t) for k, (_, t) in enumerate(ea.EXPLOSION_STEPS)] and
          all(s == [(26, 60)] for s in ss_[25:]), "%s: shot animations where SHOT_ANIM says" % what)
    beam = [sh.frame_parts(f) for f in (23, 24, 25)]
    check(all(len(p) == 1 and p[0][5] == ca.BEAM_PIECE and p[0][0] == 0 and p[0][7] == 3 << 8 for p in beam),
          "%s: the beam pieces: straight, 64 px, from the shot's position, palette 3" % what)


# =========================================================================== synthetic

def synthetic(tmp):
    print("-- synthetic")
    rom = bytes(synthetic_rom())
    templates = [("made-up template", fake_template())]
    real_dir = find_template_dir()
    if real_dir:
        templates.append(("Legion's files", template_from(real_dir)))
    for what, tfiles in templates:
        ours = ours_all(rom, te.reader(tfiles), checked=False)
        layout_checks(ours["sprites"], ca.STEM, ca.SHOT_NAME, "synthetic ROM, " + what)
        if Image is not None:
            tdir = write_template(tfiles, os.path.join(tmp, "tpl_%d" % len(what)))
            dana = dana_all(rom, tdir, os.path.join(tmp, "dana_syn_%d" % len(what)))
            compare(dana, ours["sprites"], "synthetic ROM, " + what)
            check(ours["canvas"] == (384, 272, CERB.picture_canvas(rom).tobytes()),
                  "synthetic ROM, %s: Compendium canvas as Dana's" % what)
    tfiles = templates[0][1]
    read = te.reader(tfiles)
    tpl = ca._Template(read)
    boom, boom_palette = ea._explosion_frames(rom)

    def body(r):
        return ca._body_files(tpl, ca._Sheet(r), r, ca.STEM)

    def shots(r):
        return ca._shot_files(tpl, r, boom, boom_palette, ca.SHOT_NAME)
    # refusals: the body sheet
    rnd = random.Random(3)
    recs = body_records(rnd)
    bad = list(recs)
    bad[4] = bad[4][:3] + (0xC000,)
    raises(lambda: body(bytes(synthetic_rom(body=bad))), "body: a shape-3 part refused", "shape 3")
    bad = list(recs)
    bad[-1] = bad[-1][:3] + (bad[-1][3] & ~1,)
    raises(lambda: body(bytes(synthetic_rom(body=bad))), "body: a sheet not ending on a frame refused",
           "end on a frame")
    bad = [r[:3] + ((r[3] & ~1) | (1 if k % 8 == 7 or k == len(recs) - 1 else 0),) for k, r in enumerate(recs)]
    raises(lambda: body(bytes(synthetic_rom(body=bad))), "body: a sheet of 20 frames refused", "26 needed")
    bad = list(recs)
    bad[0] = (bad[0][0], bad[0][1], (5 << 12) | (bad[0][2] & 0x3FF), bad[0][3])
    raises(lambda: body(bytes(synthetic_rom(body=bad))), "body: a part on bank 5 refused", "bank 5")
    # refusals: the shots
    srecs = [(0, 0, (8 << 12) | 192, te.flags_for(8, 8))] * 12
    raises(lambda: shots(bytes(synthetic_rom(shot=srecs[:5]))), "shots: a sheet of 5 frames refused", "11 needed")
    bad = list(srecs)
    bad[3] = (0, 0, (9 << 12) | 192, te.flags_for(8, 8))
    raises(lambda: shots(bytes(synthetic_rom(shot=bad))), "shots: a part on bank 9 refused", "bank 9")
    bad = list(srecs)
    bad[2] = (0, 0, (8 << 12) | 100, te.flags_for(8, 8))
    raises(lambda: shots(bytes(synthetic_rom(shot=bad))), "shots: a tile below 192 refused", "first tile")
    bad = list(srecs)
    bad[1] = (0, 0, (8 << 12) | (192 + SHOT_TILES_N - 1), te.flags_for(16, 16))
    raises(lambda: shots(bytes(synthetic_rom(shot=bad))), "shots: a part past the tiles refused", "past the end")
    r2 = synthetic_rom()
    struct.pack_into("<I", r2, cg.SPRITE_TABLE + 12 * ca.CERBERUS, cg.BASE + SHOT_PARTS - 8)
    raises(lambda: shots(bytes(r2)), "shots: a script before the parts refused", "end at the script")
    raises(lambda: shots(bytes(synthetic_rom(beam_map={2: (0x7F, 0x80)}))), "beam: a map tile below 0x80 refused",
           "names a tile")
    raises(lambda: shots(bytes(synthetic_rom(beam_map={1: (0x82, 0x89)}))), "beam: a map tile past the tiles refused",
           "names a tile")
    raises(lambda: shots(bytes(synthetic_rom(beam_map={3: (0x82, 0x82)}))), "beam: an empty strip refused", "empty")
    bt = bytearray(3 * 64)
    bt[70] = 0x12
    raises(lambda: shots(bytes(synthetic_rom(beam_tiles=bt))), "beam: a colour outside 0xC0-0xCE refused", "outside")
    raises(lambda: ca._pack_shots({"big": [(0, 0, 1, 0), (128, 0, 1, 0)]}, ["big"]),
           "shots: a frame wider than a page refused", "larger than a page")
    spots, pages = ca._pack_shots({"a": [(0, 0, 1, 0), (127, 0, 2, 0)], "b": [(0, 0, 3, 1), (99, 99, 3, 2)]},
                                  ["a", "b"])
    check(len(pages) == 2 and spots[0] == [(0, 0, 0, 0, 0, 128, 1, 0)] and
          spots[1] == [(0, 0, 0, 0, 1, 100, 100, 1), (0, 0, 1, 0, 0, 100, 100, 2)] and
          pages[0][0] == 1 and pages[0][127] == 2 and pages[0][128] == 3 and pages[0][100 * 128 + 99] == 0 and
          pages[1][99 * 128 + 99] == 3 and pages[1][0] == 0,
          "shots packing: one part per palette, a new row and a new page as Dana's")
    # refusals: the template and the names
    raises(lambda: ca._Template(te.reader({})), "template: Legion's files missing", "p_region.opd")
    for name, at, val, part in (("c_region.col", 0x1F, 1, "5-bit"), ("f_rgio_1.csr", 0x24, 1, "4-bit"),
                                ("f_rgio_1.csr", 0x21, 64, "128x128")):
        t2 = dict(fake_template())
        b = bytearray(t2[ca.TEMPLATE_FOLDER + name])
        b[at] = val
        t2[ca.TEMPLATE_FOLDER + name] = bytes(b)
        raises(lambda: ca._Template(te.reader(t2)), "template: %s byte 0x%X = %d refused" % (name, at, val), part)
    t2 = dict(fake_template())
    t2[ca.TEMPLATE_FOLDER + "c_region.col"] = b"\0" * 100
    raises(lambda: ca._Template(te.reader(t2)), "template: a short palette file refused", "short")
    t2 = dict(fake_template())
    t2[ca.TEMPLATE_FOLDER + "p_region.opd"] = b"\0" * 64
    raises(lambda: ca._Template(te.reader(t2)), "template: not an opd refused", "p_region.opd")
    raises(lambda: ca.body_sprite(rom, read, stem="Cm0688x"), "a stem over 6 characters refused", "1 to 6")
    raises(lambda: ca.shot_sprite(rom, read, name="a/b"), "a shot name with a slash refused", "1 to 6")
    raises(lambda: ca.build(rom, read, stem="Cm068", shot_name="Cm068"), "the same name twice refused", "own name")
    for fn in (lambda: ca.build(rom, read), lambda: ca.compendium_picture(rom), lambda: ca.poses(rom),
               lambda: ca.shot_frames(rom), lambda: ca.palette_sets(rom), lambda: ca.sheet_frames(rom)):
        raises(fn, "a changed ROM refused by the public functions", "SHA-1")


# =========================================================================== real ROM

def real_rom(tmp):
    print("-- the player's ROM and DLC")
    rom = te.load_rom()
    if rom is None:
        print("skip: the Circle of the Moon (USA) zip is not here (%s)" % te.COTM_ZIP)
        return
    tdir = find_template_dir()
    if tdir is None:
        print("skip: Legion's DLL_region folder is not in the game in use")
        return
    if Image is None:
        print("skip: Pillow is not installed (the transcription needs it)")
        return
    check(hashlib.sha1(rom).hexdigest() == cg.COTM_SHA1, "the ROM is Dana's (SHA-1)")
    read = ss.folder_reader(os.path.dirname(os.path.dirname(tdir)))
    print("     template: %s" % tdir)
    out = ca.build(rom, read)
    check(all(out["report"]["template_matches"].values()), "Legion's files are the ones recorded (sha256)")
    dana = dana_all(rom, tdir, os.path.join(tmp, "dana_real"))
    compare(dana, out["sprites"], "the player's ROM")
    for n in sorted(out["sprites"]):
        print("       %-17s %6d bytes  %s" % (n, len(out["sprites"][n]), sha(out["sprites"][n])))
    print("     body: %s; shots: %s" % (out["report"]["body_counts"], out["report"]["shot_counts"]))
    layout_checks(out["sprites"], ca.STEM, ca.SHOT_NAME, "the player's ROM")
    canvas = CERB.picture_canvas(rom)
    mine = ca.compendium_canvas(rom)
    check(mine == (384, 272, canvas.tobytes()), "Compendium canvas: Dana's pixels (sha256 %s)" % sha(mine[2]))
    pic = out["picture"]
    check(len(pic) == 128 + 384 * 272 * 4 and pic[:4] == b"DDS " and
          struct.unpack_from("<II", pic, 12) == (272, 384), "Compendium picture: 384x272 32-bit ARGB .dds")
    from hodlib import dds
    check(dds.decode(pic).tobytes() == canvas.tobytes(), "Compendium picture decodes back to Dana's canvas")
    check(ca.body_sprite(rom, read) == {n: out["sprites"][n] for n in out["report"]["body"]} and
          ca.shot_sprite(rom, read) == {n: out["sprites"][n] for n in out["report"]["shot"]},
          "body_sprite and shot_sprite give build()'s files")
    fr, an = ca.poses(rom)
    dfr, dan = CERB.poses(rom)
    check([n for n, _ in fr] == [n for n, _ in dfr] and all(a == b for (_, a), (_, b) in zip(fr, dfr)) and an == dan,
          "poses: %d composited frames, %d animations, as Dana's" % (len(fr), len(an)))
    check(ca.shot_frames(rom) == CERB.shot_frames(rom), "shot_frames: every piece as Dana's")


def main():
    tmp = tempfile.mkdtemp(prefix="cotm_cerberus_art_")
    try:
        synthetic(tmp)
        real_rom(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
