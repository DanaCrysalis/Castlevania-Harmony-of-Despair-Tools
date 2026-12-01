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
# player's own disc into free cells of one base icon sheet, as a mod's data says. No mod's icon is named here: the
# Familiars' card icon is data too (hodlib/rom_art/sotn_card_icon.json, run by the old kind sotn-card-icon).
#   {"rom": "SLUS_00067", "sheet": "item" | "sub" | "armor" | "weapon",
#    "icons": [{"cell": 0-127, "relic": n} | {"cell": 0-127, "icon": n, "palette": n}, ...]}
# relic: the icon and palette SotN draws that relic with (its relic-table row); icon + palette: any of its item icons.
# Each icon goes into its cell as put_icon does (the same sheet when it is there already; a taken cell is refused).
ROM_ICON_ROMS = {"SLUS_00067": {"source": "ps1-disc", "name": "Castlevania: Symphony of the Night (USA)",
                                "capability": "sotn-convert", "inputs": ("DRA.BIN",)}}
SOTN_MAX_RELICS, SOTN_MAX_ICONS, SOTN_MAX_PALETTES = 30, 619, 512   # (the tables' sizes in DRA.BIN, USA)
MAX_ROM_ICONS = 8
BASE_CELLS = 128   # (16 x 8 cells a base sheet)


def _whole(v, lo, hi):
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def parse(p):
    """rom-icon params checked and normalised (IconError)."""
    if not isinstance(p, dict) or set(p) != {"rom", "sheet", "icons"}:
        raise IconError("params are {rom, sheet, icons}")
    if p["rom"] not in ROM_ICON_ROMS:
        raise IconError("rom is a game code the loader reads: %s" % ", ".join(
            "%s (%s)" % (k, v["name"]) for k, v in ROM_ICON_ROMS.items()))
    if p["sheet"] not in SHEETS:
        raise IconError("sheet is one of %s" % ", ".join(SHEETS))
    icons = p["icons"]
    if not isinstance(icons, list) or not 1 <= len(icons) <= MAX_ROM_ICONS:
        raise IconError("icons: 1 to %d" % MAX_ROM_ICONS)
    out = []
    for k, ic in enumerate(icons):
        what = "icon %d" % k
        if not isinstance(ic, dict) or "cell" not in ic or set(ic) not in ({"cell", "relic"}, {"cell", "icon", "palette"}):
            raise IconError("%s: {cell, relic} or {cell, icon, palette}" % what)
        if not _whole(ic["cell"], 0, BASE_CELLS - 1):
            raise IconError("%s: cell 0 to %d" % (what, BASE_CELLS - 1))
        if "relic" in ic:
            if not _whole(ic["relic"], 0, SOTN_MAX_RELICS - 1):
                raise IconError("%s: relic 0 to %d" % (what, SOTN_MAX_RELICS - 1))
            out.append({"cell": ic["cell"], "relic": ic["relic"]})
        else:
            if not _whole(ic["icon"], 0, SOTN_MAX_ICONS - 1) or not _whole(ic["palette"], 0, SOTN_MAX_PALETTES - 1):
                raise IconError("%s: icon 0 to %d, palette 0 to %d" % (what, SOTN_MAX_ICONS - 1, SOTN_MAX_PALETTES - 1))
            out.append({"cell": ic["cell"], "icon": ic["icon"], "palette": ic["palette"]})
    if len({ic["cell"] for ic in out}) != len(out):
        raise IconError("icons: a cell is used twice")
    return {"rom": p["rom"], "sheet": p["sheet"], "icons": out}


def rom_spec(p):
    """{kind, game_code, inputs, fallback, capability} of parsed params."""
    r = ROM_ICON_ROMS[p["rom"]]
    return {"kind": r["source"], "game_code": p["rom"], "inputs": r["inputs"], "fallback": False,
            "capability": r["capability"]}


def outputs(p):
    """{name: ("file", game path, False)}: the one sheet, the game's own file changed."""
    return {"icon00_%s.dds" % p["sheet"]: ("file", sheet_path(p["sheet"]), False)}


def package_folders(p):
    return ()


def carried(p):
    return {}


def run(p, disc, read, carried_files=None):
    """{icon00_<sheet>.dds: bytes}: the game's sheet (read(rel under data/)) with each icon in its cell."""
    if disc is None:
        raise IconError("the recipe needs its disc")
    if carried_files:
        raise IconError("a ROM icon recipe reads no file of the mod's")
    path = sheet_path(p["sheet"])
    sheet = read(path[5:])
    if sheet is None:
        raise IconError("the game's %s is missing" % path)
    dra = disc.read_file("DRA.BIN")
    for ic in p["icons"]:
        icon, palette = sotn_relic_icon(dra, ic["relic"]) if "relic" in ic else (ic["icon"], ic["palette"])
        sheet = put_icon(sheet, ic["cell"], sotn_icon(dra, icon, palette), p["sheet"])
    return {"icon00_%s.dds" % p["sheet"]: sheet}
