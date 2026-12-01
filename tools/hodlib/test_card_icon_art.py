"""The card icon art (hodlib/card_icon_art.py), byte for byte against Dana's own builder.

Dana's tools are never run (CVHDmods rule: read, never execute). DANA below is a line-for-line transcription of
work/cvhdmods_dl/x/CVHDmods-main/core/tools/equip_card_icon.py card_indexes() and build() (install/uninstall left
out), on test_ooe_glyphs.DANA's transcription of core/tools/hodsprite.py (read/write of .col/.csr/.opd). The only
changes: the files are parameters (the game's files, his drawing, a temp output folder) instead of hodpaths and his
originals folder, and the print is left out.

  .venv/Scripts/python.exe -I tools/hodlib/test_card_icon_art.py
Synthetic checks always; with the installed game (gamepaths.detect(), paths.json) and Dana's repo, the byte match on
the game's own files. The game's files are only read (copied into a temp folder for the transcription).
"""
import copy
import hashlib
import io
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from hodlib import card_icon_art as ci, gamepaths, sotn_sprites as ss  # noqa: E402
from test_sotn_sprites import frame_head, make_opd  # noqa: E402
from test_ooe_glyphs import DANA as HS  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None

DANA_ART = os.path.join(REPO, "work", "cvhdmods_dl", "x", "CVHDmods-main", "core", "art", "equip_slot",
                        "card_slot_icon_source.png")
FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, part="", exc=ci.CardIconError):
    try:
        fn()
    except exc as e:
        check(part in str(e), "%s (%s)" % (what, e))
        return
    except Exception as e:  # noqa: BLE001
        check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        return
    check(False, "%s: no error" % what)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pixel_data(img):
    """Dana's img.getdata(): get_flattened_data() where Pillow has it (getdata is deprecated, gone in Pillow 14),
    getdata() on an older Pillow. The same pixels in the same order either way."""
    get = getattr(img, "get_flattened_data", None) or getattr(img, "getdata")
    return get()


# =========================================================================== DANA (transcription, see the docstring)
class DANA:
    OPD, PAGE = 'p_ui_equip0.opd', 'f_ui_equip1a.csr'
    SLOT_FRAME, DIM_FRAME = 14, 65
    CARD_FRAME, CARD_DIM_FRAME = 180, 181
    NORMAL_PALETTE, DIM_PALETTE = 6, 7
    W, H, STRIP_Y = 64, 48, 96

    @staticmethod
    def rgb8(c, top=31):
        return tuple(v * 255 // top for v in c[:3])

    @staticmethod
    def card_indexes(sp, base, art):
        header, palettes = HS.read_col(base / sp.palette)
        top = HS.col_depth(header)
        colors = {DANA.rgb8(c, top): i for i, c in reversed(list(enumerate(palettes[DANA.NORMAL_PALETTE]))) if i}
        img = Image.open(art).convert('RGBA')
        assert img.size == (DANA.W, DANA.H), f'{art.name} must be {DANA.W}x{DANA.H}, not {img.size}'
        out = []
        for r, g, b, a in pixel_data(img):  # (Dana's img.getdata(); see pixel_data for Pillow 14)
            if a < 128:
                out.append(0); continue  # noqa: E702
            assert (r, g, b) in colors, f'colour #{r:02x}{g:02x}{b:02x} is not in palette {DANA.NORMAL_PALETTE}'
            out.append(colors[(r, g, b)])
        return out

    @staticmethod
    def build(base, art, out):
        """base: folder with the original p_ui_equip0.opd, f_ui_equip1a.csr and the palette file; out: build folder."""
        W, H, STRIP_Y, PAGE, OPD = DANA.W, DANA.H, DANA.STRIP_Y, DANA.PAGE, DANA.OPD
        sp = HS.read_opd(base / OPD)
        assert len(sp.frames) == DANA.CARD_FRAME, f'{OPD} has {len(sp.frames)} frames, expected {DANA.CARD_FRAME}'
        page = sp.textures.index(next(t for t in sp.textures if t.name == PAGE))
        header, w, h, px, extra = HS.read_csr(base / PAGE)
        assert (w, h) == (128, 128)
        assert all(px[y * w + x] == 0 for y in range(STRIP_Y, h) for x in range(w)), 'strip is not empty'
        assert not any(p.page == page and p.gy + p.h > STRIP_Y for f in sp.frames for p in f.parts), 'strip is used'
        icon = DANA.card_indexes(sp, base, art)
        for y in range(H):
            for x in range(W):
                tx, ty = (x, STRIP_Y + y) if y < 32 else (64 + x, STRIP_Y + y - 32)
                px[ty * w + tx] = icon[y * W + x]
        template = sp.frames[DANA.SLOT_FRAME]
        assert len(template.parts) == 1 and (template.parts[0].w, template.parts[0].h) == (W, H)
        for palette in (DANA.NORMAL_PALETTE, DANA.DIM_PALETTE):
            f = copy.deepcopy(template); t = template.parts[0]  # noqa: E702
            f.parts = [HS.Part(t.x, t.y, page, 0, STRIP_Y, W, 32, palette << 8, t.tail),
                       HS.Part(t.x, t.y + 32, page, 64, STRIP_Y, W, 16, palette << 8, t.tail)]
            sp.frames.append(f)
        assert sp.frames[DANA.DIM_FRAME].parts[0].flags >> 8 == DANA.DIM_PALETTE
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        HS.write_opd(out / OPD, sp)
        HS.write_csr(out / PAGE, header, w, h, px, extra)
        back = HS.read_opd(out / OPD)
        assert len(back.frames) == DANA.CARD_DIM_FRAME + 1 and back.frames[DANA.CARD_FRAME].parts[1].gx == 64
        return {OPD: (out / OPD).read_bytes(), PAGE: (out / PAGE).read_bytes()}


# =========================================================================== synthetic files
PAL6 = [(0, 0, 0)] + [(2 * i, 31 - i, i) for i in range(1, 15)] + [(2, 30, 1)]   # index 15 = index 1 (tie)
COL_NAME = "c_ui_equip.col"


def make_col(depth_byte=2):
    head = bytearray(0x20)
    head[0x1F] = depth_byte
    out = bytearray(head) + bytearray(4096 * 4)
    for p in range(256):
        for i in range(16):
            r, g, b = PAL6[i] if p == 6 else ((p + i) % 32, (p * 3) % 32, i)
            out[0x20 + 4 * (16 * p + i):0x24 + 4 * (16 * p + i)] = bytes((b, g, r, 7))
    return bytes(out)


def rgb8(c, top=31):
    return tuple(v * 255 // top for v in c)


def make_png(size=(64, 48), mode="RGBA", stray=None):
    img = Image.new(mode, size)
    for y in range(size[1]):
        for x in range(size[0]):
            k = (x * 7 + y * 3) % 17
            if k == 16:
                px = rgb8(PAL6[5]) + (40,)                  # mostly transparent: index 0 (RGB: colour 5)
            elif k == 0:
                px = (0, 0, 0, 0) if mode == "RGBA" else rgb8(PAL6[2]) + (255,)
            else:
                px = rgb8(PAL6[k if k < 16 else 1]) + (200,)
            img.putpixel((x, y), px if mode == "RGBA" else px[:3])
    if stray:
        img.putpixel((3, 4), stray if mode == "RGBA" else stray[:3])
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def make_page(fill_strip=False, size=(128, 128), bits8=False, extra=b"\x01\x02tail"):
    w, h = size
    hdr = bytearray(0x230)
    hdr[0:4] = b"CSR\x00"
    hdr[0x24] = 1 if bits8 else 0
    hdr[0x100] = 0x5A
    px = [((x + y) % 15) + 1 if y < 96 else 0 for y in range(h) for x in range(w)]
    if fill_strip:
        px[100 * w + 7] = 3
    if bits8:
        struct.pack_into(">HH", hdr, 0x20, w, h)
        return bytes(hdr) + bytes(px) + extra
    return ss.csr_bytes(hdr, w, h, px) + extra


PAGES = ["f_ui_equip00.csr", "f_ui_equip1a.csr", "f_ui_equip1b.csr"]
TAIL = bytes.fromhex("0a0b0c0d0e0f")


def make_sprite(nframes=180, slot_parts=None, dim_flags=7 << 8, strip_user=False, pages=PAGES):
    frames = []
    for i in range(nframes):
        parts, boxes = [], []
        if i == 14:
            parts = slot_parts if slot_parts is not None else [(3, -5, 2, 0, 48, 64, 48, (6 << 8) | 0x11, TAIL)]
            boxes = [(1, 2, 3, 4), (-5, -6, 7, 8)]
        elif i == 65:
            parts = [(3, -5, 2, 0, 48, 64, 48, dim_flags, TAIL)]
        elif i % 9 == 0:
            parts = [(i, -i, i % 3, 8, (i * 5) % 64, 16, 32 if not (strip_user and i == 27) else 40, 6 << 8)]
            if strip_user and i == 27:
                parts = [(0, 0, 1, 0, 90, 16, 8, 6 << 8)]
        frames.append(ss.frame_record(frame_head("e%03d" % i, i, -i), boxes, parts))
    anims = [ss.anim_record(bytes(39), [(1, 4, bytes(17)), (14, 2, bytes(17))])]
    return make_opd(pages, frames, anims, palette=COL_NAME)


def dana_on(tmp, opd, page, col, png, name):
    base = Path(tmp) / (name + "_in")
    base.mkdir()
    (base / DANA.OPD).write_bytes(opd)
    (base / DANA.PAGE).write_bytes(page)
    (base / COL_NAME).write_bytes(col)
    (base / "art.png").write_bytes(png)
    return DANA.build(base, base / "art.png", Path(tmp) / (name + "_out"))


def synthetic(tmp):
    opd, page, col, png = make_sprite(), make_page(), make_col(), make_png()
    out = ci.card_icon(opd, page, col, png)
    dana = dana_on(tmp, opd, page, col, png, "syn")
    check(out["files"][ci.OPD_REL] == dana[DANA.OPD] and out["files"][ci.PAGE_REL] == dana[DANA.PAGE],
          "synthetic: both files byte for byte as Dana's builder")
    check((out["card_frame"], out["card_dim_frame"]) == (180, 181), "synthetic: frames 180/181 on a 180-frame sprite")
    doc = ss.OpdDoc(out["files"][ci.OPD_REL])
    check(doc.frame_parts(180) == [(3, -5, 1, 0, 96, 64, 32, 6 << 8), (3, 27, 1, 64, 96, 64, 16, 6 << 8)] and
          doc.frame_parts(181)[1][7] == 7 << 8 and doc.frame_head(180)[:39] == doc.frame_head(14)[:39],
          "synthetic: two parts per frame on the strip, palettes 6/7, frame 14's head")
    _, _, px = ss.csr_pixels(out["files"][ci.PAGE_REL])
    check(1 in px[96 * 128:] and 15 not in px[96 * 128:], "synthetic: tie in the palette goes to the lower index")

    rgb = make_png(mode="RGB")
    drgb = dana_on(tmp, opd, page, col, rgb, "rgb")
    check(ci.card_icon(opd, page, col, rgb)["files"] == {ci.OPD_REL: drgb[DANA.OPD], ci.PAGE_REL: drgb[DANA.PAGE]},
          "synthetic: an RGB drawing (no alpha, like Dana's) as Dana's builder")
    deep = make_col(depth_byte=1)
    png63 = io.BytesIO()
    img = Image.new("RGBA", (64, 48), rgb8(PAL6[3], 63) + (255,))
    img.save(png63, "PNG")
    o63 = ci.card_icon(opd, page, deep, png63.getvalue())
    d63 = dana_on(tmp, opd, page, deep, png63.getvalue(), "d63")
    check(list(o63["files"].values()) == list(d63.values()), "synthetic: a 6-bit palette file as Dana's builder")

    more = make_sprite(nframes=200)
    o2 = ci.card_icon(more, page, col, png)
    check((o2["card_frame"], o2["card_dim_frame"]) == (200, 201),
          "frames found by appending: 200/201 when another mod appended 20 frames first")
    o3 = ci.card_icon(make_sprite(nframes=66), page, col, png)
    check(o3["card_frame"] == 66, "frames found by appending: 66 on the smallest sprite taken (frames 14 and 65 exist)")

    files = {ci.OPD_REL: opd, ci.PAGE_REL: page, ci.MENU + COL_NAME: col}
    check(ci.card_icon_from(files.__getitem__, png) == out, "card_icon_from reads the sprite's own palette file")
    check(opd == make_sprite() and page == make_page(), "inputs are not changed")

    # ---- sharing (Familiars and Nathan): a second run finds the icon
    bopd, bpage = out["files"][ci.OPD_REL], out["files"][ci.PAGE_REL]
    check(out["already"] is False, "a fresh build says already=False")
    again = ci.card_icon(bopd, bpage, col, png)
    check(again == {"files": {ci.OPD_REL: bopd, ci.PAGE_REL: bpage}, "card_frame": 180, "card_dim_frame": 181,
                    "already": True}, "a second run finds the icon: same frames, files unchanged, already=True")
    check(ci.find_card_icon(bopd, bpage, col, png) == {"card_frame": 180, "card_dim_frame": 181},
          "find_card_icon on the build: 180/181")
    check(ci.find_card_icon(opd, page, col, png) is None, "find_card_icon on the game's files: None")
    a2 = ci.card_icon(o2["files"][ci.OPD_REL], o2["files"][ci.PAGE_REL], col, png)
    check((a2["already"], a2["card_frame"]) == (True, 200), "a second run on the 200-frame sprite finds 200/201")
    w, h, bpx = ss.csr_pixels(bpage)
    k = 100 * w + 9                                     # a drawn pixel of the strip, changed
    bpx[k] = 1 if bpx[k] != 1 else 2
    one_off = ss.csr_bytes(bpage[:ss.CSR_HEADER], w, h, bpx) + bpage[ss.CSR_HEADER + w * h // 2:]
    check(ci.find_card_icon(bopd, one_off, col, png) is None, "find_card_icon: one changed strip pixel -> None")
    raises(lambda: ci.card_icon(bopd, one_off, col, png), "a strip with one changed pixel is refused", "already uses")
    raises(lambda: ci.card_icon(bopd, bpage, col, make_png(stray=rgb8(PAL6[9]) + (255,))),
           "the frames and a strip drawn from another drawing are refused", "already uses")
    trimmed = ss.OpdDoc(bopd)
    del trimmed.frames[180:]
    raises(lambda: ci.card_icon(trimmed.to_bytes(), bpage, col, png), "frames removed but strip kept is refused",
           "not empty")
    one = ss.OpdDoc(bopd)
    del one.frames[181:]
    raises(lambda: ci.card_icon(one.to_bytes(), bpage, col, png), "only the normal frame kept is refused",
           "already uses")
    swapped = ss.OpdDoc(bopd)
    swapped.frames[180], swapped.frames[181] = swapped.frames[181], swapped.frames[180]
    raises(lambda: ci.card_icon(swapped.to_bytes(), bpage, col, png), "the two frames in the other order are refused",
           "already uses")
    extra = ss.OpdDoc(bopd)
    extra.frames.append(extra.frames[180])
    raises(lambda: ci.card_icon(extra.to_bytes(), bpage, col, png), "a third frame on the strip is refused",
           "already uses")

    # ---- refusals: one error type
    E = ci.CardIconError
    raises(lambda: ci.card_icon(opd, out["files"][ci.PAGE_REL], col, png), "a page whose strip is drawn", "not empty")
    raises(lambda: ci.card_icon(opd, make_page(fill_strip=True), col, png), "one pixel in the strip", "not empty")
    raises(lambda: ci.card_icon(out["files"][ci.OPD_REL], page, col, png), "frames using the strip", "already uses")
    raises(lambda: ci.card_icon(make_sprite(strip_user=True), page, col, png), "a frame reaching into the strip",
           "frame 27")
    raises(lambda: ci.card_icon(make_sprite(pages=["f_ui_equip00.csr", "x.csr", "y.csr"]), page, col, png),
           "the page is not in the sprite's list", "no page")
    raises(lambda: ci.card_icon(make_sprite(nframes=60), page, col, png), "too few frames", "60 frames")
    raises(lambda: ci.card_icon(make_sprite(slot_parts=[(0, 0, 2, 0, 48, 64, 48, 6 << 8)] * 2), page, col, png),
           "frame 14 with two parts", "frame 14")
    raises(lambda: ci.card_icon(make_sprite(slot_parts=[(0, 0, 2, 0, 48, 32, 48, 6 << 8)]), page, col, png),
           "frame 14 not 64x48", "frame 14")
    raises(lambda: ci.card_icon(make_sprite(slot_parts=[]), page, col, png), "frame 14 empty", "frame 14")
    raises(lambda: ci.card_icon(make_sprite(dim_flags=6 << 8), page, col, png), "frame 65 not palette 7", "frame 65")
    raises(lambda: ci.card_icon(b"\x03t" + bytes(100), page, col, png), "a damaged sprite file", "p_ui_equip0.opd")
    raises(lambda: ci.card_icon(b"nope", page, col, png), "not a sprite file", "not an opd")
    raises(lambda: ci.card_icon(None, page, col, png), "no sprite bytes at all", "p_ui_equip0.opd")
    raises(lambda: ci.card_icon(opd, make_page(bits8=True), col, png), "an 8-bit page", "8-bit")
    raises(lambda: ci.card_icon(opd, make_page(size=(128, 64)), col, png), "a 128x64 page", "128x64")
    raises(lambda: ci.card_icon(opd, page[:0x230 + 100], col, png), "a cut page", "too short")
    raises(lambda: ci.card_icon(opd, page[:0x10], col, png), "a page without its header", "too short")
    raises(lambda: ci.card_icon(opd, page, col[:1000], png), "a short palette file", "palette file")
    raises(lambda: ci.card_icon(opd, page, col[:0x1F] + b"\x09" + col[0x20:], png), "an unknown colour depth",
           "depth")
    raises(lambda: ci.card_icon(opd, page, col, make_png(size=(48, 48))), "a 48x48 drawing", "64x48")
    raises(lambda: ci.card_icon(opd, page, col, make_png(stray=(1, 2, 3, 255))), "a colour not in palette 6",
           "#010203")
    raises(lambda: ci.card_icon(opd, page, col, b"\x89PNG not really"), "a damaged PNG", "PNG")
    raises(lambda: ci.card_icon_from({}.__getitem__, png), "card_icon_from: missing sprite", ci.OPD_REL)
    raises(lambda: ci.card_icon_from({ci.OPD_REL: opd, ci.PAGE_REL: page}.__getitem__, png),
           "card_icon_from: missing palette file", COL_NAME)
    bad_name = make_opd(PAGES, [], [], palette="../x.col")
    raises(lambda: ci.card_icon_from({ci.OPD_REL: bad_name}.__getitem__, png), "card_icon_from: a path as palette",
           "odd palette")
    check(issubclass(E, ValueError), "CardIconError is a ValueError")


# =========================================================================== the game's own files
def real_game(tmp):
    data = gamepaths.detect().get("game_data")
    if not data or not os.path.isfile(DANA_ART):
        print("skip real files: no installed game found (paths.json) or no Dana repo")
        return
    if "game_fresh_v060" in os.path.normpath(data).replace("\\", "/").split("/"):
        print("skip real files: paths.json points at game_fresh_v060 (never used for tests)")
        return
    read = ss.folder_reader(os.path.join(data, "data"))
    try:
        opd, page = read(ci.OPD_REL), read(ci.PAGE_REL)
        col = read(ci.MENU + ss.OpdDoc(opd).palette)
    except (ss.SotnSpriteError, OSError) as e:
        print("skip real files: %s" % e)
        return
    before = [sha(opd), sha(page)]
    png = Path(DANA_ART).read_bytes()
    out = ci.card_icon_from(read, png)
    dana = dana_on(tmp, opd, page, col, png, "real")
    print("     game data: %s" % data)
    check(out["files"][ci.OPD_REL] == dana[DANA.OPD], "real: p_ui_equip0.opd byte for byte as Dana's builder (%s)"
          % sha(dana[DANA.OPD])[:16])
    check(out["files"][ci.PAGE_REL] == dana[DANA.PAGE], "real: f_ui_equip1a.csr byte for byte as Dana's builder (%s)"
          % sha(dana[DANA.PAGE])[:16])
    check((out["card_frame"], out["card_dim_frame"]) == (180, 181),
          "real: card_frame=%d card_dim_frame=%d (Dana: 180/181)" % (out["card_frame"], out["card_dim_frame"]))
    again = ci.card_icon(out["files"][ci.OPD_REL], out["files"][ci.PAGE_REL], col, png)
    check(again["already"] and (again["card_frame"], again["card_dim_frame"]) == (180, 181) and
          again["files"] == out["files"], "real: a second run on the build finds the icon (180/181, files unchanged)")
    check([sha(read(ci.OPD_REL)), sha(read(ci.PAGE_REL))] == before, "real: the game's files are unchanged")


def main():
    if Image is None:
        print("Pillow is missing: nothing tested")
        return 1
    tmp = tempfile.mkdtemp(prefix="card_icon_")
    try:
        synthetic(tmp)
        real_game(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
