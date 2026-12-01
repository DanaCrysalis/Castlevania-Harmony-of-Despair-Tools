"""Editor sprites: each enemy's idle (or standing) animation, rendered from the game's own sprite data.

  python tools/extract_sprites.py [--review DIR] [names...]

Reads the opd/csr/col sprite files (see hodlib/sprites.py) and writes, per enemy name of EnemyParam*.dat:
  library/sprites/<name>.png    horizontal strip of equally sized frames
  library/sprites/<name>.json   {frames, w, h, origin: [ox, oy], durations: [ms...], faces: "left"|"right",
                                 source, anim}
  library/sprites/index.json    {name: "<name>.json"}
origin is the pixel of the strip frame that goes on the spawn point.  Ground enemies stand on their spawn
point in the game's stage data (spawn y is the floor), so for them the origin is the feet (bottom centre
of the pivot column); airborne ones use the sprite's own pivot.  faces is the way the art looks when
drawn unmirrored; the set-file facing bit (x & 1) = 1 means facing right.
--review DIR additionally writes contact sheets of the results for checking by eye.
"""
import argparse
import glob
import hashlib
import json
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hodlib import library  # noqa: E402
from hodlib.sprites import Sprite  # noqa: E402

OUT = os.path.join(library.ROOT, "library", "sprites")
BASE = os.path.join(library.GAME_DATA, "data", "opd")

# enemy name -> opd path (relative to data/opd for the base game, to the content folder for DLC) and options:
#   anim: animation name (or index) to use; layers: extra animations drawn on the same timeline
#   (behind = drawn first); frame: a single static frame index; ground: True/False overrides the
#   stage-data guess; faces: "right" when the art faces right.
SPEC = {
    "zombi": ("enemy/zombi/p_zombi.opd", {"anim": "aruki", "ground": True}),
    "armc02": ("enemy/armc02/p_armc02.opd", {}),
    "ya_skl": ("enemy/ya_skl/p_ya_skl.opd", {"anim": "A_SKEL_0"}),
    "sf_bor": ("enemy/sf_bor/p_sf_bor.opd", {"anim": "A_BOR1"}),
    "axe_am": ("enemy/axe_am/P_AXE_AM.OPD", {}),
    "eye": ("enemy/eye/p_eye.opd", {}),
    "amala": ("enemy/amala/p_amala.opd", {}),
    "nirus": ("enemy/nirus/p_nirus.opd", {"frame": 6}),   # (its only animation, A_RIDER, rides a bird the game never shows;
    #                                                      frames 6-10 are the Fleaman on foot, as its code plays them)
    "fm68": ("enemy/fm68/p_fm68.opd", {}),
    "boosk": ("enemy/boosk/p_boosk.opd", {"anim": "A_KABSKL0", "layers": ["KABSKL  FACE"], "layers_behind": False,
                                          "layer_dy": [-21]}),   # (its code puts the face on top of the body; checked in the game)
    #   (the file also holds a Skelerang, A_BOOSK*; the Spittle Bone is the wall skeleton, KABSKL, with its face)
    "honeb": ("enemy/honeb/p_honeb.opd", {}),
    "minoHD": ("enemy/mino_HD/p_mino_HD.opd", {}),
    "sf_une": ("enemy/sf_une/p_sf_une.opd", {"anim": "A_UNE3"}),
    "syoku": ("enemy/fu_he/p_fu_he.opd", {"frame": 44, "ground": True}),   # (its class draws with fu_he's file; frame 44 is the
    #   whole plant, roots, vine and head, as the game shows it (checked in the game 2026-11-16))
    "matan0": ("enemy/matan0/P_matan0.opd", {}),
    "ent": ("enemy/ent/p_ent00.opd", {}),
    "pros": ("enemy/pros/p_pros.opd", {"anim": "wait"}),
    "oferia": ("enemy/oferia/p_oferia.opd", {}),
    "fu_he": ("enemy/fu_he/p_fu_he.opd", {"anim": 4, "paloff": 1}),   # (animations 0-2 are the Man-eating Plant's; 4 is the
    #   Ectoplasm, drawn in the game with palette row 8: orange with a blue edge, checked in the game 2026-11-16)
    "imp": ("enemy/imp/p_imp.opd", {}),
    "wdrag": ("enemy/wdrag/p_wdrag.opd", {"frame": 0}),
    "maze": ("enemy/maze/p_maze.opd", {}),
    "succ": ("enemy/succ/p_succ.opd", {}),
    "grasha": ("enemy/grasha/p_grasha.opd", {}),
    "cyupa": ("enemy/cyupa/p_cyupa.opd", {}),
    "medusa": ("enemy/medusa/p_medusa.opd", {}),
    "majo": ("enemy/majo/p_majo.opd", {}),
    "sakyu": ("enemy/sakyu/p_sakyu.opd", {"anim": "fly"}),
    "frdm": ("enemy/frdm00/p_frdm00.opd", {"idx_body": [3, 1, 101, 78]}),   # (as the game draws its jointed body: checked
    #   in the game 2026-11-16; the sprite pages' full-body frame is a paler 16-colour drawing)
    "buer": ("enemy/buer/p_buer.opd", {"frame": 22}),
    "snip0": ("enemy/snip0/p_snip0.opd", {"anim": "wait"}),
    "troop": ("enemy/troop/p_troop.opd", {"frame": 20, "paloff": 3}),   # (rows 3-5: the green set; row 0 is orange)
    "frank": ("enemy/FRANK/P_FRANK.OPD", {}),
    "dula00": ("enemy/dula00/p_dula00.opd", {"anim": 4}),
    "harpy": ("enemy/harpy/p_harpy.opd", {}),
    "fu_sg": ("enemy/fu_sg/p_fu_sg.opd", {}),
    "disk00": ("enemy/disk00/p_disk00.opd", {}),
    "sedm": ("enemy/sedm00/p_sedm00.opd", {"idx_body": [3, 3, 101, 82]}),
    "mimi00": ("enemy/mimi00/p_mimi00.opd", {"anim": "wait"}),
    "halfh": ("enemy/halfh/p_halfh.opd", {"faces": "right"}),
    "YA_SK7": ("enemy/YA_SK7/P_YA_SK7.OPD", {"anim": "A_SK7_TAIKI"}),
    "thdm": ("enemy/thdm00/p_thdm00.opd", {"idx_body": [3, 1, 101, 78]}),
    "spec00": ("enemy/spec00/p_spec00.opd", {}),
    "evil": ("enemy/evil/p_evil.opd", {}),
    "final": ("enemy/final/p_final00.opd", {}),
    "fafni": ("boss/fafni/p_fafni_00.opd", {}),
    "puppet": ("boss/puppet/p_puppet.opd", {"anim": "normal"}),
    "last": ("boss/last/p_last.opd", {"frame": "largest"}),
    "brau": ("enemy/brau/p_brau00.opd", {}),
    "death": ("boss/sgami00/p_sgami00.opd", {"anim": "fly"}),   # (boss/death is an unused older Death; sgami00 is the game's)
    "x1dr00": ("boss/X1DR00/P_X1DR00.OPD", {"anim": "wait"}),
    "x1dr01": ("boss/X1DR01/P_X1DR01.OPD", {}),
    "DRA3": ("boss/DRA3/P_DRA3.OPD", {}),
    # Pyramid map pack: shipped in the base game data
    "asyu": ("boss/asyu/p_asyu.opd", {"anim": "wait", "layers": ["wait  mant"]}),
    "mum": ("enemy/mum/p_mum.opd", {"anim": "walk"}),
    # DLC (no palette offsets: the ones once set here only made up for read_col swapping red and blue)
    "DLL_FuFugubara": ("Legend_of_Fuma.pkg/data/enemy/DLL_fuguba/p_fuguba.opd", {"anim": "walk"}),
    "DLL_FuHisyouka": ("Legend_of_Fuma.pkg/data/enemy/DLL_hisyouka/p_hisyouka.opd", {}),
    "DLL_FuSimon": ("Legend_of_Fuma.pkg/data/enemy/DLL_sklsimon/p_sklsimon.opd", {"anim": "walk"}),
    "DLL_FuHannya": ("Legend_of_Fuma.pkg/data/enemy/DLL_hannya/p_hannya.opd", {}),
    "DLL_FuKetsugan": ("Legend_of_Fuma.pkg/data/enemy/DLL_ketsugan/p_ketsugan.opd", {"anim": "fly"}),
    "DLL_FuHiguruma": ("Legend_of_Fuma.pkg/data/enemy/DLL_higuru/p_higuru.opd", {"anim": "walk"}),
    "DLL_FuDokugan": ("Legend_of_Fuma.pkg/data/enemy/DLL_dokugan/p_dokugan.opd", {}),
    "DLL_FuKyokotsu": ("Legend_of_Fuma.pkg/data/enemy/DLL_kyokotsu/p_kyokotsu.opd", {}),
    "DLL_FuRyukibi": ("Legend_of_Fuma.pkg/data/enemy/DLL_ryukibi/p_ryukibi.opd", {"anim": "walk"}),
    "DLL_Ryukotsu": ("Legend_of_Fuma.pkg/data/enemy/DLL_ryukotsu/p_ryukotsu.opd", {"anim": "ryukotuki taiki"}),
    "DLL_FuHbsr": ("Legend_of_Fuma.pkg/data/enemy/DLL_hibashira/p_hibashira.opd", {"frame": 7}),
    "DLL_PSanfauglir": ("Lord_of_Flies.pkg/data/enemy/DLL_PSanfauglir/p_fenrai.opd", {}),
    "DLL_PSberrigan": ("Lord_of_Flies.pkg/data/enemy/DLL_PSberrigan/p_beriga.opd", {}),
    "DLL_PSgaibon": ("Lord_of_Flies.pkg/data/enemy/DLL_PSgaibon/p_gyaibo.opd", {}),
    "DLL_PsBeel": ("Lord_of_Flies.pkg/data/enemy/DLL_PsBeel/P_BEL.OPD", {}),
    "DLL_PSfishh": ("One_Who_is_Many.pkg/data/enemy/DLL_PSfishh/p_fmhb.opd", {}),
    "DLL_PSkillerf": ("One_Who_is_Many.pkg/data/enemy/DLL_PSkillerf/p_uo.opd", {}),
    "DLL_PSukobach": ("One_Who_is_Many.pkg/data/enemy/DLL_PSukobach/p_ukback.opd", {}),
    "DLL_Region": ("One_Who_is_Many.pkg/data/enemy/DLL_region/p_region.opd", {}),
    "DLL_FcGuillotine": ("Origins.pkg/data/enemy/DLL_FCgilo/p_FCgilo.opd", {}),
    "DLL_FCzombi": ("Origins.pkg/data/enemy/DLL_FCzombi/p_FCzombi.opd", {"ground": True}),
    "DLL_FClance": ("Origins.pkg/data/enemy/DLL_FCarmor/p_FCarmor.opd", {"anim": "walk"}),
    "DLL_FCaxe": ("Origins.pkg/data/enemy/DLL_FCarmor/p_FCarmor.opd", {"anim": "axe  walk"}),
    "DLL_FCpanther": ("Origins.pkg/data/enemy/DLL_FCpanther/p_FCpanther.opd", {"anim": "wait"}),
    "DLL_FCghost": ("Origins.pkg/data/enemy/DLL_FCghost/p_FCghost.opd", {}),
    "DLL_FCbat": ("Origins.pkg/data/enemy/DLL_FCbat/p_FCbat.opd", {"anim": "wait"}),
    "DLL_FCbonep": ("Origins.pkg/data/enemy/DLL_FCbonep/p_FCbonep.opd", {"anim": "wait"}),
    "DLL_FCcrow": ("Origins.pkg/data/enemy/DLL_FCcrow/p_FCcrow.opd", {"anim": "wait"}),
    "DLL_FCredskl": ("Origins.pkg/data/enemy/DLL_FCskl/p_FCskl.opd", {"anim": "red skl", "ground": True}),
    "DLL_FCskl": ("Origins.pkg/data/enemy/DLL_FCskl/p_FCskl.opd", {"anim": "skl"}),
    "DLL_FCwhitedra": ("Origins.pkg/data/enemy/DLL_FCwhitedra/p_FCwhitedra.opd", {}),
    "DLL_FCmeduhead": ("Origins.pkg/data/enemy/DLL_FCmeduhead/p_FCmeduhead.opd", {}),
    "DLL_FCnomi": ("Origins.pkg/data/enemy/DLL_FCnomi/p_FCnomi.opd", {"anim": "taiki"}),
    "DLL_FCfishman": ("Origins.pkg/data/enemy/DLL_FCfishman/p_FCfishman.opd", {"anim": "walk", "ground": True}),
    "DLL_FCaltair": ("Origins.pkg/data/enemy/DLL_FCnomi/p_FCnomi.opd", {"anim": "washi"}),
    "DLL_FCbigbat": ("Origins.pkg/data/enemy/DLL_FCbigbat/p_FCbigbat.opd", {"anim": "wait"}),
    "DLL_FCmedusa": ("Origins.pkg/data/enemy/DLL_FCmedusa/p_FCmedusa.opd", {"anim": "medusa"}),
    "DLL_FCmummy": ("Origins.pkg/data/enemy/DLL_FCmummy/p_FCmummy.opd", {"anim": "wait"}),
    "DLL_FCfranc": ("Origins.pkg/data/enemy/DLL_FCfranc/p_FCfranc.opd", {"anim": "wait"}),
    "DLL_FCdeath": ("Origins.pkg/data/enemy/DLL_FCdeath/p_FCdeath.opd", {"anim": "death"}),
    "DLL_FcDracula": ("Origins.pkg/data/enemy/DLL_FcDracula/p_FCdracula.opd", {}),
}
IDLE_WORDS = ["待機", "ニュートラル", "wait", "taiki", "normal", "idle", "fly", "walk", "aruki", "歩行", "移動"]


def anim_name(a):
    raw = a.name.encode("latin-1")
    for enc in ("cp932", "latin-1"):
        try:
            return raw.decode(enc).strip()
        except UnicodeDecodeError:
            pass
    return a.name


def find_anim(opd, want):
    if isinstance(want, int):
        return opd.anims[want]
    for a in opd.anims:
        if a.name == want:
            return a
    for a in opd.anims:
        if anim_name(a).lower() == want.strip().lower():
            return a
    raise KeyError("no animation %r in %s" % (want, opd.path))


def drawable(opd, a):
    return a.keys and all(k[0] < len(opd.frames) for k in a.keys) and \
        any(opd.frames[k[0]].parts for k in a.keys)


def pick_largest(opd):
    """No usable animation (a code- or skeleton-driven sprite): show the biggest frame, which for these is
    usually the artist's assembled reference pose."""
    def area(i):
        b = opd.frames[i].bbox()
        return ((b[2] - b[0]) * (b[3] - b[1]) if b else 0, len(opd.frames[i].parts), i)
    best = max(range(len(opd.frames)), key=area)
    return "frame %d" % best, [([best], 0)]


def pick(opd, opts):
    """-> (description, [(frame indices per layer), duration in 1/60 s])"""
    if opts.get("frame") == "largest":
        return pick_largest(opd)
    if "frame" in opts:
        return "frame %d" % opts["frame"], [([opts["frame"]], 0)]
    a = None
    if "anim" in opts:
        a = find_anim(opd, opts["anim"])
    else:
        named = [x for x in opd.anims if drawable(opd, x)]
        for w in IDLE_WORDS:
            hit = [x for x in named if w.lower() in anim_name(x).lower()]
            if hit:
                a = hit[0]
                break
        if a is None and named:
            a = named[0]
    if a is None:
        return pick_largest(opd)
    layers = [a] + [find_anim(opd, n) for n in opts.get("layers", [])]
    keys = []
    dys = opts.get("layer_dy") or [0] * len(layers[1:])   # (per extra layer: pixels it is drawn lower, negative = higher)
    if len(dys) != len(layers) - 1:
        raise ValueError("layer_dy needs one value per extra layer (%d layers, %d values)" % (len(layers) - 1, len(dys)))
    for i, (f, dur) in enumerate(a.keys):
        fs = []
        for la, dy in zip(layers[1:], dys):
            if la.keys:
                fr = la.keys[min(i, len(la.keys) - 1)][0]
                fs.append((fr, dy) if dy else fr)
        keys.append((fs + [f] if opts.get("layers_behind", True) else [f] + fs, dur))
    return anim_name(a), keys


def ground_stats():
    """name -> list of (floor y - spawn y) over every enemy placed in the extracted stages."""
    out = {}
    for f in glob.glob(os.path.join(glob.escape(library.ROOT), "library", "*", "stage.json")):
        s = json.load(open(f))
        w, h = s["width"], s["height"]
        cells = os.path.join(os.path.dirname(f), "cells.bin")
        if not os.path.exists(cells):
            continue
        hit = np.fromfile(cells, dtype="<u2", offset=8 * w * h, count=w * h).reshape(h, w) & 0xFF
        floor = hit != 0                     # solid, platforms and slopes
        for mode in ("normal", "hard"):
            for e in s.get(mode, {}).get("enemies", []):
                cx, y = (e["x"] >> 1) // 16, e["y"] & 0x3FFF
                if not 0 <= cx < w:
                    continue
                cy = y // 16
                while cy < h and not floor[cy, cx]:
                    cy += 1
                if cy < h:
                    out.setdefault(e["name"], []).append(cy * 16 - y)
    return out


def is_ground(name, stats, opts):
    if "ground" in opts:
        return opts["ground"]
    gaps = stats.get(name, [])
    if not gaps:
        return False
    near = sum(1 for g in gaps if -2 <= g <= 3)
    return near >= 0.4 * len(gaps)


def source_name(path):
    """Where a sprite came from, for reference: relative to the tools when on the same drive, else absolute."""
    try:
        return os.path.relpath(path, library.ROOT).replace(os.sep, "/")
    except ValueError:   # (another drive)
        return path.replace(os.sep, "/")


def resolve(rel):
    """A sprite file: in the base game's data/opd, else in an official DLC folder. DLC paths are written with this
    machine's folder name ("Legend_of_Fuma.pkg/data/...") but folders are named after the player's package files,
    so every official DLC folder is searched for the part after it."""
    p = os.path.join(BASE, rel)
    if os.path.exists(p):
        return p
    tail = rel.split("/", 1)[1] if "/" in rel and rel.split("/", 1)[0].lower().endswith(".pkg") else rel
    for folder in library.official_folders():
        p = os.path.join(folder, tail)
        if os.path.exists(p):
            return p
    return None


def build(name, rel, opts, stats, recolor=None):
    """recolor: called with the loaded Sprite before drawing (the level editor's custom enemy colours)."""
    path = resolve(rel)
    if not path:
        raise FileNotFoundError(rel)
    sp = Sprite(path)
    if recolor:
        recolor(sp)
    if opts.get("paloff"):          # the enemy's code selects another palette row of its bank
        for f in sp.opd.frames:
            for pt in f.parts:
                pt.pal += opts["paloff"]
    if opts.get("idx_body"):
        return idx_body_sprite(name, path, sp, opts, stats)
    desc, keys = pick(sp.opd, opts)
    keys = [([(i, 0) if isinstance(i, int) else i for i in fs], d) for fs, d in keys]   # (frame, dy) pairs
    boxes = [(b[0], b[1] + dy, b[2], b[3] + dy) for fs, _ in keys for i, dy in fs for b in [sp.opd.frames[i].bbox()] if b]
    if not boxes:
        raise ValueError("empty frames")
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    frames = []
    for fs, _ in keys:
        img = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for i, dy in fs:
            layer, _ = sp.render(i, (x0, y0 - dy, x1, y1 - dy))
            m = layer[..., 3] > 0
            img[m] = layer[m]
        frames.append(img)
    durs = [max(1, d) * 1000.0 / 60 for _, d in keys]
    if len(frames) == 1:
        durs = [0]
    ground = is_ground(name, stats, opts)
    w, h = x1 - x0, y1 - y0
    origin = [-x0, h if ground else -y0]
    # Skeleton-driven sprites (troop, final...) keep their parts far from the pivot: centre on the art.
    if not 0 <= origin[0] <= w:
        origin[0] = w // 2
    if not 0 <= origin[1] <= h:
        origin[1] = h // 2
    strip = np.concatenate(frames, 1)
    return {
        "img": strip, "frames": len(frames), "w": x1 - x0, "h": y1 - y0, "origin": origin,
        "durations": [int(round(d)) for d in durs], "faces": opts.get("faces", "left"),
        "ground": ground, "source": source_name(path), "anim": desc,
    }


def idx_body_sprite(name, path, sp, opts, stats):
    """A jointed (jnt2) enemy drawn from its indexed texture p_<stem>_idx.dds, as the game draws its body: 16-bit texels whose
    high byte indexes its whole palette (sp.col, all rows: the sprite pages' frames use one 16-colour row and come out
    paler). opts["idx_body"] = [x0, y0, x1, y1]: the texture's full-body picture."""
    import struct as _st
    tex = os.path.join(os.path.dirname(path), os.path.splitext(os.path.basename(path))[0] + "_idx.dds")
    raw = open(tex, "rb").read()
    th, tw = _st.unpack_from("<II", raw, 12)
    idx = np.frombuffer(raw[128:128 + th * tw * 2], np.uint8).reshape(th, tw, 2)[..., 1].astype(int)
    x0, y0, x1, y1 = opts["idx_body"]
    cut = idx[y0:y1, x0:x1]
    img = sp.col.reshape(-1, 4)[cut].astype(np.uint8)
    img[cut == 0] = 0
    h, w = img.shape[:2]
    ground = is_ground(name, stats, opts)
    return {
        "img": np.ascontiguousarray(img), "frames": 1, "w": w, "h": h, "origin": [w // 2, h if ground else h // 2],
        "durations": [0], "faces": opts.get("faces", "left"), "ground": ground, "source": source_name(tex),
        "anim": "body texture %s" % opts["idx_body"],
    }


def enemy_names():
    names = []
    files = [os.path.join(library.GAME_DATA, "data", "enemy", "EnemyParam.dat")]
    files += [os.path.join(f, "data", "enemy", "EnemyParam%02d.dat" % library.package_number(f)) for f in library.official_folders()]
    files = [f for f in files if os.path.exists(f)]
    for f in files:
        b = open(f, "rb").read()
        n = struct.unpack_from(">I", b, 8)[0]
        for i in range(n):
            names.append(b[12 + 0x60 * i + 0x50:12 + 0x60 * (i + 1)].split(b"\0")[0].decode("ascii"))
    return list(dict.fromkeys(names))


def review_sheet(results, path, scale=2):
    cells = [(n, r) for n, r in results.items()]
    cw = max(min(r["w"], 200) for _, r in cells) + 62
    ch = max(min(r["h"], 200) for _, r in cells) + 24
    cols = 10
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows), (70, 70, 90, 255))
    dr = ImageDraw.Draw(sheet)
    for k, (n, r) in enumerate(cells):
        cx, cy = (k % cols) * cw, (k // cols) * ch
        fr = Image.fromarray(r["img"][:, :r["w"]]).crop((0, 0, min(r["w"], 200), min(r["h"], 200)))
        pp = os.path.join(library.ROOT, "library", "portraits", n + ".png")
        px = 0
        if os.path.exists(pp):
            pim = Image.open(pp).convert("RGBA")
            pim.thumbnail((48, 48))
            sheet.alpha_composite(pim, (cx + 3, cy + 14))
            px = pim.width + 4
        sheet.alpha_composite(fr, (cx + 5 + px, cy + 14))
        ox, oy = cx + 5 + px + r["origin"][0], cy + 14 + r["origin"][1]
        dr.line([(ox - 3, oy), (ox + 3, oy)], fill=(255, 0, 0, 255))
        dr.line([(ox, oy - 3), (ox, oy + 3)], fill=(255, 0, 0, 255))
        dr.text((cx + 2, cy + 1), "%s %d%s" % (n, r["frames"], " G" if r["ground"] else ""), fill=(255, 255, 255, 255))
    sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--review")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    stats = ground_stats()
    names = enemy_names()
    todo = args.names or names
    index_path = os.path.join(OUT, "index.json")
    index = json.load(open(index_path)) if args.names and os.path.exists(index_path) else {}
    results, missing = {}, []
    for name in todo:
        if name not in SPEC:
            missing.append((name, "no sprite mapping"))
            continue
        rel, opts = SPEC[name]
        try:
            r = build(name, rel, opts, stats)
        except Exception as e:  # noqa: BLE001 - report and carry on
            missing.append((name, "%s: %s" % (type(e).__name__, e)))
            continue
        Image.fromarray(r["img"]).save(os.path.join(OUT, name + ".png"))
        meta = {k: v for k, v in r.items() if k != "img"}
        meta["image"] = name + ".png"
        meta["v"] = hashlib.sha1(r["img"].tobytes()).hexdigest()[:10]   # the editor adds it to the picture's URL
        json.dump(meta, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
        index[name] = name + ".json"
        results[name] = r
        print("%-16s %2d frames %3dx%-3d origin %-10s %s  [%s]" % (
            name, r["frames"], r["w"], r["h"], r["origin"], "ground" if r["ground"] else "pivot ", r["anim"]))
    json.dump(dict(sorted(index.items())), open(index_path, "w"), indent=1)
    for name, why in missing:
        print("MISSING", name, "-", why)
    print("%d/%d enemy types have sprites" % (len(index), len(names)))
    if args.review:
        os.makedirs(args.review, exist_ok=True)
        items = list(results.items())
        for i in range(0, len(items), 30):
            review_sheet(dict(items[i:i + 30]), os.path.join(args.review, "review_%d.png" % (i // 30)))


if __name__ == "__main__":
    main()
