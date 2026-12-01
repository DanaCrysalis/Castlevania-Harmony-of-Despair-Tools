"""The equipment screen's card icon, for the CVHDmods Familiars and Nathan ports (FAMILIARS_PORT.md #14, feature
card-icon).

A clean reimplementation of DanaCrysalis's builder, read from its source (never run):
  core/tools/equip_card_icon.py  card_indexes(), build()   (install/uninstall left out: nothing is written here)
His drawing core/art/equip_slot/card_slot_icon_source.png (64x48) is carried in the mod as an input.

The equipment screen's row icons are frames of data/opd/menu/p_ui_equip0.opd: one 64x48 part, 4-bit, palette 6 of
the sprite's palette file (c_ui_equip.col); the same pixels with palette 7 are the dimmed look. The Enchanted row is
frame 14 (dimmed: 65). This adds the card as two new frames at the end of the frame list, without moving anything
the game uses:
  card_frame      = the card, palette 6 (normal)      card_dim_frame = card_frame + 1, palette 7 (dimmed)
Their head and hitboxes are frame 14's, each has two parts: rows 0-31 of the drawing at (0, 96) and rows 32-47 at
(64, 96) of texture page f_ui_equip1a.csr, whose bottom strip (rows 96-127) is empty in the game's file and used by
no frame. The frame numbers are the ones the appending gives (180/181 on the game's own file); the proxy's
card-icon.txt keys card_frame / card_dim_frame take them. Frame numbers of 256 and up (a sprite another mod grew a
lot first) are taken but untested in game: the stock file and Dana's build give 180/181.

Byte-exact with Dana: the sprite is written the way his hodsprite.write_opd writes it (records not changed come out
as read: hodlib/sotn_sprites.OpdDoc), the page the way his write_csr does. One deliberate difference: he asserts the
sprite has exactly 180 frames (his "already patched?" check). Here any count of 66 frames or more is taken (frames 14
and 65 must exist; the row icons themselves are frames 11-26 and 62-77 on the game's file), so that frames another
mod appended first do not stop it. On the game's own file the bytes are his.

Shared between the Familiars and Nathan ports: both need the icon, whichever builds first adds it and the other finds
it. find_card_icon() recognises a finished icon: the strip (rows 96-127 of the page) holds exactly what card_icon
would draw from this drawing and palette, and two adjacent frames are exactly the two card_icon appends (palettes 6
then 7, frame 14's head, hitboxes and part tail, the same positions), with no other frame on the strip. card_icon()
then returns the files unchanged with those frame numbers and "already": True. Anything partial or different (strip
drawn but frames missing, frames there but strip different, another frame on the strip) is refused.

  card_icon(opd, page, col, png) -> {"files": {data/ path: bytes}, "card_frame": n, "card_dim_frame": n + 1,
                                     "already": bool}
  find_card_icon(opd, page, col, png) -> {"card_frame": n, "card_dim_frame": n + 1} or None
  card_icon_from(read, png)      card_icon() with the three game files read through read(rel) (rel relative to the
                                 game's data/ folder, e.g. sotn_sprites.folder_reader(<game_data>/data))
Errors: CardIconError only (also from find_card_icon for files that are not the game's kind). Pillow reads the PNG
(as Dana's does).
"""
import io
import struct

from . import sotn_sprites as _ss

__all__ = ["CardIconError", "card_icon", "find_card_icon", "card_icon_from", "OPD_REL", "PAGE_REL", "MENU"]

MENU = "opd/menu/"
OPD_REL, PAGE_REL = MENU + "p_ui_equip0.opd", MENU + "f_ui_equip1a.csr"
PAGE_NAME = "f_ui_equip1a.csr"
SLOT_FRAME, DIM_FRAME = 14, 65              # the game's Enchanted-row icon (normal, dimmed)
NORMAL_PALETTE, DIM_PALETTE = 6, 7
W, H, STRIP_Y = 64, 48, 96
PAGE_W = PAGE_H = 128


class CardIconError(ValueError):
    pass


def _need(cond, what):
    if not cond:
        raise CardIconError(what)


def _png_rgba(png):
    try:
        from PIL import Image
    except ImportError:
        raise CardIconError("the card icon needs Pillow to read its drawing") from None
    try:
        img = Image.open(io.BytesIO(png))
        img.load()
        return img.convert("RGBA")
    except Exception as e:  # noqa: BLE001  (Pillow raises many kinds for a damaged file)
        raise CardIconError("the card drawing is not a PNG Pillow can read (%s)" % e) from None


def _card_indexes(col, png):
    """The drawing as palette indexes of palette 6 (Dana's card_indexes): alpha below 128 is index 0, every other
    pixel must be one of the palette's colours 1-15 (8-bit, v * 255 // depth); the lowest index wins a tie."""
    _need(isinstance(col, (bytes, bytearray)) and len(col) >= 0x20 + 4096 * 4, "the palette file is too short")
    try:
        top = _ss.col_top(col[:0x20])
    except _ss.SotnSpriteError as e:
        raise CardIconError(str(e)) from None
    base = 0x20 + 4 * 16 * NORMAL_PALETTE
    colors = {}
    for i in range(15, 0, -1):
        b, g, r = col[base + 4 * i:base + 4 * i + 3]
        colors[(r * 255 // top, g * 255 // top, b * 255 // top)] = i
    img = _png_rgba(png)
    _need(img.size == (W, H), "the card drawing must be %dx%d, not %dx%d" % ((W, H) + img.size))
    out, raw = [], img.tobytes()                # RGBA bytes: the pixels Dana's img.getdata() gives
    for k in range(0, len(raw), 4):
        r, g, b, a = raw[k:k + 4]
        if a < 128:
            out.append(0)
            continue
        _need((r, g, b) in colors, "colour #%02x%02x%02x of the card drawing is not in palette %d"
              % (r, g, b, NORMAL_PALETTE))
        out.append(colors[(r, g, b)])
    return out


def _inputs(opd, page):
    """The checks on the sprite and the page both card_icon() and find_card_icon() need, and what they read."""
    try:
        doc = _ss.OpdDoc(opd)
    except _ss.SotnSpriteError as e:
        raise CardIconError("p_ui_equip0.opd: %s" % e) from None
    except Exception as e:  # noqa: BLE001  (not bytes at all)
        raise CardIconError("p_ui_equip0.opd: not a sprite file (%s)" % e) from None
    names = [n.lower() for n in doc.texture_names()]
    _need(PAGE_NAME in names, "p_ui_equip0.opd has no page %s in its page list" % PAGE_NAME)
    pageno = names.index(PAGE_NAME)
    _need(len(doc.frames) > DIM_FRAME, "p_ui_equip0.opd has %d frames, not the game's row icons (frames %d and %d)"
          % (len(doc.frames), SLOT_FRAME, DIM_FRAME))
    template = doc.frame_parts(SLOT_FRAME)
    _need(len(template) == 1 and template[0][5:7] == (W, H),
          "frame %d of p_ui_equip0.opd is not one %dx%d part (the Enchanted-row icon)" % (SLOT_FRAME, W, H))
    dim = doc.frame_parts(DIM_FRAME)
    _need(dim and dim[0][7] >> 8 == DIM_PALETTE,
          "frame %d of p_ui_equip0.opd does not use palette %d (the dimmed row icon)" % (DIM_FRAME, DIM_PALETTE))

    _need(isinstance(page, (bytes, bytearray)) and len(page) >= _ss.CSR_HEADER, "%s is too short" % PAGE_NAME)
    _need(page[0x24] != 1, "%s is an 8-bit page, not the game's 4-bit one" % PAGE_NAME)
    w, h = struct.unpack_from(">HH", page, 0x20)
    _need((w, h) == (PAGE_W, PAGE_H), "%s is %dx%d, not %dx%d" % (PAGE_NAME, w, h, PAGE_W, PAGE_H))
    n = w * h // 2
    _need(len(page) >= _ss.CSR_HEADER + n, "%s is too short" % PAGE_NAME)
    _, _, px = _ss.csr_pixels(page)

    rec = doc.frames[SLOT_FRAME]
    nh = struct.unpack_from(">H", rec, 39)[0]
    hitboxes = [struct.unpack_from(">hhhh", rec, 45 + 8 * k) for k in range(nh)]
    tail = rec[45 + 8 * nh + 16:45 + 8 * nh + 22]
    tx, ty = template[0][:2]
    card = [_ss.frame_record(rec[:45], hitboxes, [                 # the two frames card_icon appends
        (tx, ty, pageno, 0, STRIP_Y, W, 32, palette << 8, tail),
        (tx, ty + 32, pageno, 64, STRIP_Y, W, 16, palette << 8, tail)]) for palette in (NORMAL_PALETTE, DIM_PALETTE)]
    return doc, pageno, px, n, card


def _strip_users(doc, pageno):
    return [i for i in range(len(doc.frames))
            if any(p[2] == pageno and p[4] + p[6] > STRIP_Y for p in doc.frame_parts(i))]


def _draw(px, icon):
    """The drawing into the page's pixels: rows 0-31 -> (0, 96); rows 32-47 -> (64, 96)."""
    for y in range(H):
        for x in range(W):
            tx, ty = (x, STRIP_Y + y) if y < 32 else (64 + x, STRIP_Y + y - 32)
            px[ty * PAGE_W + tx] = icon[y * W + x]


def _find(doc, pageno, px, card, col, png):
    pair = [i for i in range(len(doc.frames) - 1) if doc.frames[i] == card[0] and doc.frames[i + 1] == card[1]]
    if not pair or _strip_users(doc, pageno) != [pair[0], pair[0] + 1]:
        return None
    strip = px[STRIP_Y * PAGE_W:]
    if not any(strip):
        return None
    want = [0] * (PAGE_W * PAGE_H)
    _draw(want, _card_indexes(col, png))
    if strip != want[STRIP_Y * PAGE_W:]:
        return None
    return {"card_frame": pair[0], "card_dim_frame": pair[0] + 1}


def find_card_icon(opd, page, col, png):
    """{"card_frame": n, "card_dim_frame": n + 1} when the card icon this drawing and palette give is already in the
    files, exactly as card_icon() adds it (see the module docstring); None otherwise."""
    doc, pageno, px, _, card = _inputs(opd, page)
    return _find(doc, pageno, px, card, col, png)


def card_icon(opd, page, col, png):
    """The changed p_ui_equip0.opd and f_ui_equip1a.csr (see the module docstring); the files unchanged, with
    "already": True, when find_card_icon() finds the icon there."""
    doc, pageno, px, n, card = _inputs(opd, page)
    found = _find(doc, pageno, px, card, col, png)
    if found:
        return dict(found, files={OPD_REL: bytes(opd), PAGE_REL: bytes(page)}, already=True)
    users = _strip_users(doc, pageno)
    _need(not users, "frame %d of p_ui_equip0.opd already uses rows %d-%d of %s (card icon already added?)"
          % ((users or [0])[0], STRIP_Y, PAGE_H - 1, PAGE_NAME))
    _need(not any(px[STRIP_Y * PAGE_W:]), "rows %d-%d of %s are not empty (card icon already added?)"
          % (STRIP_Y, PAGE_H - 1, PAGE_NAME))

    _draw(px, _card_indexes(col, png))
    new_page = _ss.csr_bytes(page[:_ss.CSR_HEADER], PAGE_W, PAGE_H, px) + bytes(page[_ss.CSR_HEADER + n:])
    card_frame = len(doc.frames)
    doc.frames += card
    _need(len(doc.frames) <= 0xFFFF, "p_ui_equip0.opd has too many frames")
    return {"files": {OPD_REL: doc.to_bytes(), PAGE_REL: new_page},
            "card_frame": card_frame, "card_dim_frame": card_frame + 1, "already": False}


def card_icon_from(read, png):
    """card_icon() over the game's files read through read(rel): p_ui_equip0.opd, f_ui_equip1a.csr and the palette
    file the sprite names (c_ui_equip.col), all in data/opd/menu/."""
    def get(rel):
        try:
            return read(rel)
        except CardIconError:
            raise
        except Exception as e:  # noqa: BLE001  (the reader's own error: missing file, unreadable folder)
            raise CardIconError("%s: %s" % (rel, e)) from None
    opd = get(OPD_REL)
    try:
        palette = _ss.OpdDoc(opd).palette
    except Exception as e:  # noqa: BLE001
        raise CardIconError("p_ui_equip0.opd: %s" % e) from None
    _need(palette and "/" not in palette and "\\" not in palette and ".." not in palette,
          "p_ui_equip0.opd names an odd palette file %r" % palette)
    return card_icon(opd, get(PAGE_REL), get(MENU + palette), png)
