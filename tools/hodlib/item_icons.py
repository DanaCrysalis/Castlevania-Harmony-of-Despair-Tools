"""Item icons: the game's icon sheets, Symphony of the Night's item icons (the generic resource recipe kind rom-icon:
parse, rom_spec, outputs, run below) and its familiar-card icon (the old kind sotn-card-icon, rom-icon with
hodlib/rom_art/sotn_card_icon.json), hodlib/resrecipes.py.

Ported from Dana's (Discord: danacrysalis) CVHDmods tools mods/familiars/tools/alucard_familiars.py (the SotN card
icon) and mods/nathan/tools/nathan_card_icons.py (the sheet layout), used with permission.

HoD draws an item's menu icon and its pickup from one 16x16 cell of an icon sheet: four sheets, 256 px wide, 16 cells
a row, uncompressed 16-bit big-endian A1R5G5B5 after a 128-byte DDS header (data/gimmick/icon/icon00_item, _sub,
_armor, _weapon.dds). Souls, and so the familiar cards, draw from the sub sheet; a soul row's icon word is its cell.
The game takes all four sheets from the highest-numbered DLC package that ships data/item/icon/icon<NN>_*.dds
(82595678); no official package does, so the base sheets are the ones in use and a mod's icon goes into a free cell
of the base sub sheet (one sheet for every mod: each adds only its own cell, and finds it already there when run on
another mod's version). A package of a level or another tool that ships its own sheets would hide these cells.

SotN's familiar card: its seven card relics (Bat ... Nosedevil Card, relics 18-24 of DRA.BIN's relic table at +0x8720,
16-byte rows, icon and palette words at +8) share icon 265 / palette 272 of its 16x16 4-bit item icons (DRA.BIN
+0x25324, 128 bytes each; palettes +0x388D4, 16 PS1 colours of 15 bits each, colour 0 transparent).
"""
import struct

CELL, COLUMNS = 16, 16
HEADER = 128
SUB_SHEET = "data/gimmick/icon/icon00_sub.dds"
CARD_CELL = 81   # (Dana's: row 5, free in the base sub sheet; Nathan's CotM cards took 80 in Dana's build)
SOTN_RELICS, SOTN_RELIC_SIZE, SOTN_BAT_CARD = 0x8720, 16, 18
SOTN_ICONS, SOTN_PALETTES = 0x25324, 0x388D4


class IconError(ValueError):
    """A sheet or a disc file that is not laid out as expected, or a cell that is taken."""


def sheet_size(data):
    """(width, height) of an icon sheet; IconError unless it is one."""
    if len(data) < HEADER or data[:4] != b"DDS ":
        raise IconError("not a DDS icon sheet")
    height, width = struct.unpack_from("<II", data, 12)
    bits, masks = struct.unpack_from("<I", data, 88)[0], struct.unpack_from("<4I", data, 92)
    if bits != 16 or masks != (0x7C00, 0x3E0, 0x1F, 0x8000):
        raise IconError("not an A1R5G5B5 icon sheet (%d bits, masks %s)" % (bits, ", ".join("%X" % m for m in masks)))
    if width != CELL * COLUMNS or not height or height % CELL or len(data) != HEADER + width * height * 2:
        raise IconError("not a %d px wide 16-bit icon sheet (%dx%d, %d bytes)" % (CELL * COLUMNS, width, height, len(data)))
    return width, height


def _cell_origin(width, height, cell):
    if not 0 <= cell < (height // CELL) * COLUMNS:
        raise IconError("cell %d is outside the sheet (%d cells)" % (cell, (height // CELL) * COLUMNS))
    return cell % COLUMNS * CELL, cell // COLUMNS * CELL


def cell_pixels(data, cell):
    """The cell's 256 16-bit pixels (row by row)."""
    width, height = sheet_size(data)
    x0, y0 = _cell_origin(width, height, cell)
    return [struct.unpack_from(">H", data, HEADER + ((y0 + y) * width + x0 + x) * 2)[0]
            for y in range(CELL) for x in range(CELL)]


def cell_is_empty(data, cell):
    """No opaque pixel (alpha bit 0x8000) in the cell."""
    return not any(px & 0x8000 for px in cell_pixels(data, cell))


def icon_pixels(icon):
    """A 16x16 icon ([[(r, g, b, a)] x 16] x 16, a 0 or 255) as the sheet's 256 A1R5G5B5 pixels."""
    out = []
    for row in icon:
        for r, g, b, a in row:
            out.append((0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | (b >> 3)) if a else 0)
    return out


def put_icon(data, cell, icon, sheet="sub"):
    """The sheet with `icon` (icon_pixels form or rows of RGBA) in `cell`; the same bytes when the cell already holds
    exactly it; IconError when the cell holds something else."""
    px = icon if isinstance(icon, list) and len(icon) == CELL * CELL and isinstance(icon[0], int) else icon_pixels(icon)
    have = cell_pixels(data, cell)
    if have == px:
        return bytes(data)
    if any(p & 0x8000 for p in have):
        raise IconError("icon cell %d of the %s sheet is taken (by the game or another mod)" % (cell, sheet))
    width, height = sheet_size(data)
    x0, y0 = _cell_origin(width, height, cell)
    out = bytearray(data)
    for y in range(CELL):
        for x in range(CELL):
            struct.pack_into(">H", out, HEADER + ((y0 + y) * width + x0 + x) * 2, px[y * CELL + x])
    return bytes(out)


# A mod's own 16x16 drawing in a free cell of one of the four sheets (resource recipe item-icon-art). Which sheet an
# item draws from goes by its kind: consumables use the item sheet, and a consumable row's icon word (game record +48,
# u16) is its cell (sub_823C9448 reads useset +48; the base rows hold their own index, 0-61); the base item sheet
# fills cells 0-75 (checked 2026-11-30 on the dev game files; to confirm in game with Jump Boots).
SHEETS = ("item", "sub", "armor", "weapon")


def sheet_path(sheet):
    """The game path of a base icon sheet ("item", "sub", "armor" or "weapon")."""
    if sheet not in SHEETS:
        raise IconError("an icon sheet is one of %s" % ", ".join(SHEETS))
    return "data/gimmick/icon/icon00_%s.dds" % sheet


def png_icon(png):
    """A 16x16 PNG drawing as 16 rows of 16 (r, g, b, a) pixels, alpha 0 or 255 (the sheets have one alpha bit: a pixel
    half or more opaque is drawn). IconError for another size or a file Pillow can't read."""
    import io
    try:
        from PIL import Image
    except ImportError:
        raise IconError("an icon drawing needs Pillow to read it") from None
    try:
        img = Image.open(io.BytesIO(png))
        img.load()
        img = img.convert("RGBA")
    except Exception as e:  # noqa: BLE001  (Pillow raises many kinds for a damaged file)
        raise IconError("the icon drawing is not a PNG Pillow can read (%s)" % e) from None
    if img.size != (CELL, CELL):
        raise IconError("the icon drawing is %dx%d, not %dx%d" % (img.size[0], img.size[1], CELL, CELL))
    rows = [[(lambda r, g, b, a: (r, g, b, 255) if a >= 128 else (0, 0, 0, 0))(*img.getpixel((x, y)))
             for x in range(CELL)] for y in range(CELL)]
    if not any(a for row in rows for *_c, a in row):
        raise IconError("the icon drawing is empty")
    return rows


def with_drawing(sheet_bytes, cell, png, sheet="item"):
    """The sheet with a mod's PNG drawing in `cell` (the same bytes when it is there already)."""
    return put_icon(sheet_bytes, cell, png_icon(png), sheet)


def sotn_card_icon(dra):
    """SotN's familiar-card icon from its DRA.BIN: 16 rows of 16 (r, g, b, a) pixels."""
    if len(dra) < SOTN_PALETTES + 512 * 32:
        raise IconError("DRA.BIN is too short")
    icons = {struct.unpack_from("<HH", dra, SOTN_RELICS + (SOTN_BAT_CARD + i) * SOTN_RELIC_SIZE + 8) for i in range(5)}
    if len(icons) != 1:
        raise IconError("DRA.BIN's card relics do not share one icon (%s): not the USA disc" % sorted(icons))
    icon, palette = icons.pop()   # (265, 272 on the USA disc)
    return sotn_icon(dra, icon, palette)


def sotn_relic_icon(dra, relic):
    """(icon, palette) numbers of SotN relic `relic` (its row of DRA.BIN's relic table: the words at +8)."""
    at = SOTN_RELICS + relic * SOTN_RELIC_SIZE
    if not 0 <= relic < SOTN_MAX_RELICS or at + 12 > len(dra):
        raise IconError("relic %d is outside DRA.BIN's relic table" % relic)
    return struct.unpack_from("<HH", dra, at + 8)


def sotn_icon(dra, icon, palette):
    """SotN's 16x16 4-bit item icon `icon` drawn in its palette `palette` (DRA.BIN's icon and palette tables): 16 rows
    of 16 (r, g, b, a) pixels; IconError for an icon or palette outside the file, or an empty icon."""
    if not (0 <= icon < SOTN_MAX_ICONS and 0 <= palette < SOTN_MAX_PALETTES) or \
            SOTN_ICONS + icon * 128 + 128 > len(dra) or SOTN_PALETTES + palette * 32 + 32 > len(dra):
        raise IconError("DRA.BIN's icon %d / palette %d is outside the file" % (icon, palette))
    pixels = dra[SOTN_ICONS + icon * 128:SOTN_ICONS + icon * 128 + 128]
    colours = struct.unpack_from("<16H", dra, SOTN_PALETTES + palette * 32)
    rows = []
    for y in range(CELL):
        row = []
        for x in range(CELL):
            i = y * CELL + x
            c = colours[pixels[i // 2] >> 4 * (i % 2) & 15]
            row.append((0, 0, 0, 0) if c == 0 else
                       ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31, 255))
        rows.append(row)
    if not any(a for row in rows for *_c, a in row):
        raise IconError("DRA.BIN's icon %d is empty" % icon)
    return rows


def with_card_icon(sheet, dra, cell=CARD_CELL):
    """The sub sheet with SotN's card icon in `cell` (the same bytes when it is there already)."""
    return put_icon(sheet, cell, sotn_card_icon(dra))


# ------------------------------------------------------------------------------------------------ rom-icon
# The generic ROM icon kind (resource recipe "rom-icon", docs/research/ROM_ART_RECIPES.md 9): icons drawn from the
# player's own disc, ROM or disk image into free cells of one base icon sheet, as a mod's data says. No mod's icon is
# named here: the Familiars' card icon is data too (hodlib/rom_art/sotn_card_icon.json, run by the old kind
# sotn-card-icon).
#   {"rom": <a ROM_ICON_ROMS key>, "sheet": "item" | "sub" | "armor" | "weapon", "icons": [{"cell": 0-127, ...}, ...]}
# Each icon's other keys go by the rom:
#   SLUS_00067 (SotN USA disc, DRA.BIN): {relic} (the icon and palette SotN draws that relic with: its relic-table
#       row) or {icon, palette} (any of its 16x16 item icons).
#   AAME (Circle of the Moon USA ROM): {parts, tiles, tiles_size, palette} and optionally tile_base, lz77: one OAM
#       frame (cotm_gfx's part records from `parts` up to the first that ends a frame, at most MAX_COTM_PARTS) drawn
#       from 4-bit tiles at `tiles` (BIOS LZ77 when lz77; tile_base: the VRAM tile the game loads them at) in the
#       16-colour palette at `palette` (ROM offsets, numbers or "0x..." strings). At most 16x16, centred in the cell.
#       Nathan's card: parts 0x454140, tiles 0x4548A4 (0x1BC0 bytes, tile_base 768), palette 0x453EC0.
#   PC98-RUSTY (Rusty's PC-98 hard-disk image): {tbl, rgb, frame} and optionally dat (the .TBL's name with .DAT),
#       crop [x0, x1] (the columns kept, the whole height) and size [w, h] (nearest-neighbour to it, at most 16x16):
#       frame `frame` of a .TBL/.DAT sheet (hodlib/pc98.py) in the .RGB's colours, centred in the cell. Rusty's
#       sub-weapon pickups: PAGE2.TBL frames 6-9 in BG1.RGB, crop [6, 26], size [16, 15].
# Each icon goes into its cell as put_icon does (the same sheet when it is there already; a taken cell is refused).
ROM_ICON_ROMS = {"SLUS_00067": {"source": "ps1-disc", "name": "Castlevania: Symphony of the Night (USA)",
                                "capability": "sotn-convert"},
                 "AAME": {"source": "gba-rom", "name": "Castlevania: Circle of the Moon (USA)",
                          "capability": "cotm-convert"},
                 # (a PC-98 hard disk has no game code: the name a pc98-hdi source's accept entries give Rusty, as
                 # rom-sprite's; the release is told by its files' sha256)
                 "PC98-RUSTY": {"source": "pc98-hdi", "name": "Rusty (PC-98, C-Lab)", "capability": "pc98-convert"}}
SOTN_MAX_RELICS, SOTN_MAX_ICONS, SOTN_MAX_PALETTES = 30, 619, 512   # (the tables' sizes in DRA.BIN, USA)
MAX_ROM_ICONS = 8
BASE_CELLS = 128   # (16 x 8 cells a base sheet)
MAX_COTM_PARTS = 16
COTM_ROM_SIZE = 8 << 20   # (cotm_gfx.ROM_SIZE: the one range every AAME recipe reads)
MAX_PC98_FRAME = 4095
PC98_NAME = r"[A-Za-z0-9_.\-]{1,64}(/[A-Za-z0-9_.\-]{1,64}){0,7}\Z"   # (romart.PC98_PATH_RE: a file on the disk)


def _whole(v, lo, hi):
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def _offset(v, what, limit):
    """A ROM offset: a whole number or a hex string "0x..." (as rom-sprite's)."""
    import re
    if isinstance(v, str) and re.fullmatch(r"0x[0-9A-Fa-f]{1,8}", v):
        v = int(v, 16)
    if not _whole(v, 0, limit):
        raise IconError("%s: an offset in the ROM (0 to 0x%X, a number or \"0x...\")" % (what, limit))
    return v


def _pc98_path(v, what):
    import re
    if not isinstance(v, str) or not re.fullmatch(PC98_NAME, v) or any(x in ("", ".", "..") for x in v.split("/")):
        raise IconError("%s: a file on the disk (letters, digits, _ . -; folders with /)" % what)
    return v


def _pair(v, lo, hi, what, rule):
    if not (isinstance(v, list) and len(v) == 2 and all(_whole(x, lo, hi) for x in v)):
        raise IconError("%s: %s" % (what, rule))
    return list(v)


def _icon_sotn(ic, what):
    if set(ic) not in ({"cell", "relic"}, {"cell", "icon", "palette"}):
        raise IconError("%s: {cell, relic} or {cell, icon, palette}" % what)
    if "relic" in ic:
        if not _whole(ic["relic"], 0, SOTN_MAX_RELICS - 1):
            raise IconError("%s: relic 0 to %d" % (what, SOTN_MAX_RELICS - 1))
        return {"cell": ic["cell"], "relic": ic["relic"]}
    if not _whole(ic["icon"], 0, SOTN_MAX_ICONS - 1) or not _whole(ic["palette"], 0, SOTN_MAX_PALETTES - 1):
        raise IconError("%s: icon 0 to %d, palette 0 to %d" % (what, SOTN_MAX_ICONS - 1, SOTN_MAX_PALETTES - 1))
    return {"cell": ic["cell"], "icon": ic["icon"], "palette": ic["palette"]}


def _icon_cotm(ic, what):
    need, opt = {"cell", "parts", "tiles", "tiles_size", "palette"}, {"tile_base", "lz77"}
    if not need <= set(ic) <= need | opt:
        raise IconError("%s: {cell, parts, tiles, tiles_size, palette} and optionally tile_base, lz77" % what)
    out = {"cell": ic["cell"]}
    for k in ("parts", "tiles", "palette"):
        out[k] = _offset(ic[k], "%s %s" % (what, k), COTM_ROM_SIZE - 1)
    if not _whole(ic["tiles_size"], 32, 1 << 20):
        raise IconError("%s: tiles_size 32 to 1 MB" % what)
    if not _whole(ic.get("tile_base", 0), 0, 1023):
        raise IconError("%s: tile_base 0 to 1023" % what)
    if not isinstance(ic.get("lz77", False), bool):
        raise IconError("%s: lz77 is true or false" % what)
    out.update(tiles_size=ic["tiles_size"], tile_base=ic.get("tile_base", 0), lz77=ic.get("lz77", False))
    return out


def _icon_pc98(ic, what):
    need, opt = {"cell", "tbl", "rgb", "frame"}, {"dat", "crop", "size"}
    if not need <= set(ic) <= need | opt:
        raise IconError("%s: {cell, tbl, rgb, frame} and optionally dat, crop, size" % what)
    tbl = _pc98_path(ic["tbl"], what + " tbl")
    if not tbl.upper().endswith(".TBL"):
        raise IconError("%s: tbl names a .TBL file" % what)
    out = {"cell": ic["cell"], "tbl": tbl, "dat": _pc98_path(ic.get("dat", tbl[:-4] + ".DAT"), what + " dat"),
           "rgb": _pc98_path(ic["rgb"], what + " rgb")}
    if not _whole(ic["frame"], 0, MAX_PC98_FRAME):
        raise IconError("%s: frame 0 to %d" % (what, MAX_PC98_FRAME))
    out["frame"] = ic["frame"]
    if "crop" in ic:
        c = _pair(ic["crop"], 0, 640, what + " crop", "[x0, x1]: the columns kept, 0 <= x0 < x1")
        if c[0] >= c[1]:
            raise IconError("%s crop: [x0, x1]: the columns kept, 0 <= x0 < x1" % what)
        out["crop"] = c
    if "size" in ic:
        out["size"] = _pair(ic["size"], 1, CELL, what + " size", "[w, h], 1 to %d each" % CELL)
    return out


_ICON_PARSERS = {"ps1-disc": _icon_sotn, "gba-rom": _icon_cotm, "pc98-hdi": _icon_pc98}


def parse(p):
    """rom-icon params checked and normalised (IconError)."""
    if not isinstance(p, dict) or set(p) != {"rom", "sheet", "icons"}:
        raise IconError("params are {rom, sheet, icons}")
    if not isinstance(p["rom"], str) or p["rom"] not in ROM_ICON_ROMS:
        raise IconError("rom is a game code the loader reads: %s" % ", ".join(
            "%s (%s)" % (k, v["name"]) for k, v in ROM_ICON_ROMS.items()))
    if p["sheet"] not in SHEETS:
        raise IconError("sheet is one of %s" % ", ".join(SHEETS))
    icons = p["icons"]
    if not isinstance(icons, list) or not 1 <= len(icons) <= MAX_ROM_ICONS:
        raise IconError("icons: 1 to %d" % MAX_ROM_ICONS)
    one = _ICON_PARSERS[ROM_ICON_ROMS[p["rom"]]["source"]]
    out = []
    for k, ic in enumerate(icons):
        what = "icon %d" % k
        if not isinstance(ic, dict) or "cell" not in ic:
            raise IconError("%s: an object with a cell" % what)
        if not _whole(ic["cell"], 0, BASE_CELLS - 1):
            raise IconError("%s: cell 0 to %d" % (what, BASE_CELLS - 1))
        out.append(one(ic, what))
    if len({ic["cell"] for ic in out}) != len(out):
        raise IconError("icons: a cell is used twice")
    return {"rom": p["rom"], "sheet": p["sheet"], "icons": out}


def _range_key(offset, size):   # (romart.range_key: a ROM range a resources block takes by {offset, size})
    return "@0x%X:%d" % (offset, size)


def rom_spec(p):
    """{kind, game_code, inputs, fallback, capability} of parsed params: the disc's DRA.BIN, the whole CotM ROM (one
    range, as rom-sprite's), or the PC-98 files the icons name."""
    r = ROM_ICON_ROMS[p["rom"]]
    if r["source"] == "ps1-disc":
        inputs = ("DRA.BIN",)
    elif r["source"] == "gba-rom":
        inputs = (_range_key(0, COTM_ROM_SIZE),)
    else:
        seen = []
        for ic in p["icons"]:
            seen += [k for k in (ic["tbl"], ic["dat"], ic["rgb"]) if k not in seen]
        inputs = tuple(seen)
    return {"kind": r["source"], "game_code": p["rom"], "inputs": inputs, "fallback": False,
            "capability": r["capability"]}


def outputs(p):
    """{name: ("file", game path, False)}: the one sheet, the game's own file changed."""
    return {"icon00_%s.dds" % p["sheet"]: ("file", sheet_path(p["sheet"]), False)}


def package_folders(p):
    return ()


def carried(p):
    return {}


def _centred(w, h, rgba, what):
    """A w x h picture (rows of (r, g, b, a)) centred in a 16x16 cell (Dana's put_icon: the spare pixels split, the
    odd one after), as 16 rows of 16."""
    if w > CELL or h > CELL:
        raise IconError("%s is %dx%d: an icon is at most %dx%d" % (what, w, h, CELL, CELL))
    x0, y0 = (CELL - w) // 2, (CELL - h) // 2
    rows = [[(0, 0, 0, 0)] * CELL for _ in range(CELL)]
    for y in range(h):
        rows[y0 + y][x0:x0 + w] = rgba[y * w:(y + 1) * w]
    if not any(a for row in rows for *_c, a in row):
        raise IconError("%s draws nothing" % what)
    return rows


def cotm_icon(rom, ic):
    """A CotM OAM frame (parsed icon params) as 16 rows of 16 (r, g, b, a); rom: the ROM's bytes (cotm_gfx.check_rom)."""
    from . import cotm_gfx as cg
    what = "the frame at 0x%X" % ic["parts"]
    try:
        t = ic["tiles"]
        tiles = cg.lz77(rom, t) if ic["lz77"] else rom[t:t + ic["tiles_size"]]
        if len(tiles) < ic["tiles_size"] and not ic["lz77"]:
            raise IconError("%s: its tiles run past the ROM" % what)
        end = ic["parts"]   # (up to the first record that ends a frame: what follows it may not be part records)
        while end + 8 <= min(len(rom), ic["parts"] + 8 * MAX_COTM_PARTS):
            end += 8
            if struct.unpack_from("<H", rom, end - 2)[0] & 1:
                break
        frames, _rest = cg.read_parts(rom, ic["parts"], end)
        if not frames:
            raise IconError("%s: no part ends a frame within %d parts" % (what, MAX_COTM_PARTS))
        pieces = []
        for part in frames[0]:
            if part.tile < ic["tile_base"]:
                raise IconError("%s: a part below the first tile" % what)
            pieces.append(cg.baked(part, tiles, ic["tile_base"]))
        _x, _y, w, h, px = cg.compose(pieces)
        pal = cg.palette5(rom, ic["palette"])
    except cg.CotmGfxError as e:
        raise IconError("%s: %s" % (what, e)) from None
    rgba = [(0, 0, 0, 0) if not v else cg.rgb8(pal[v]) + (255,) for v in px]
    return _centred(w, h, rgba, what)


def _taps(n, new):
    """The source column (or row) of each of `new` nearest-neighbour pixels from `n`: Pillow's Image.NEAREST pixel for
    pixel (ImagingScaleAffine: the first centre at half a step, then the step added in doubles, truncated; so 16 to 15
    rows takes row 7, not 8, as Dana's Image.resize does)."""
    step, at, out = n / new, n / new * 0.5, []
    for _ in range(new):
        out.append(min(n - 1, int(at)))
        at += step
    return out


def _nearest(w, h, px, nw, nh):
    """Nearest-neighbour resize of w x h pixels to nw x nh, as Pillow's Image.NEAREST (_taps)."""
    cols = _taps(w, nw)
    return [px[y * w + x] for y in _taps(h, nh) for x in cols]


def pc98_icon(read, ic):
    """A PC-98 sheet frame (parsed icon params) as 16 rows of 16 (r, g, b, a); read(path) -> the disk file's bytes."""
    from . import pc98
    what = "%s frame %d" % (ic["tbl"], ic["frame"])
    try:
        sheet = pc98.Sheet(read(ic["tbl"]), read(ic["dat"]), ic["tbl"])
        pal = pc98.palette(read(ic["rgb"]), ic["rgb"])
        w, h, px = sheet.frame(ic["frame"])
    except pc98.Pc98Error as e:
        raise IconError(str(e)) from None
    if "crop" in ic:
        x0, x1 = ic["crop"]
        if x1 > w:
            raise IconError("%s is %d wide: crop [%d, %d] is outside it" % (what, w, x0, x1))
        px = [px[y * w + x] for y in range(h) for x in range(x0, x1)]
        w = x1 - x0
    if "size" in ic:
        px = _nearest(w, h, px, *ic["size"])
        w, h = ic["size"]
    rgba = [(0, 0, 0, 0) if v is None else tuple(c * 17 for c in pal[v]) + (255,) for v in px]
    return _centred(w, h, rgba, what)


def run(p, disc, read, carried_files=None):
    """{icon00_<sheet>.dds: bytes}: the game's sheet (read(rel under data/)) with each icon in its cell. disc: the
    source's files by the keys rom_spec names (read_file)."""
    if disc is None:
        raise IconError("the recipe needs its disc")
    if carried_files:
        raise IconError("a ROM icon recipe reads no file of the mod's")
    path = sheet_path(p["sheet"])
    sheet = read(path[5:])
    if sheet is None:
        raise IconError("the game's %s is missing" % path)
    src = ROM_ICON_ROMS[p["rom"]]["source"]
    if src == "ps1-disc":
        dra = disc.read_file("DRA.BIN")
        drawn = [sotn_icon(dra, *(sotn_relic_icon(dra, ic["relic"]) if "relic" in ic else (ic["icon"], ic["palette"])))
                 for ic in p["icons"]]
    elif src == "gba-rom":
        from . import cotm_gfx as cg
        try:
            rom = cg.check_rom(disc.read_file(_range_key(0, COTM_ROM_SIZE)))
        except cg.CotmGfxError as e:
            raise IconError(str(e)) from None
        drawn = [cotm_icon(rom, ic) for ic in p["icons"]]
    else:
        drawn = [pc98_icon(disc.read_file, ic) for ic in p["icons"]]
    for ic, icon in zip(p["icons"], drawn):
        sheet = put_icon(sheet, ic["cell"], icon, p["sheet"])
    return {"icon00_%s.dds" % p["sheet"]: sheet}
