"""Generic ROM weapon sprites: a HoD weapon sprite made from a weapon slot of the player's own Symphony of the Night disc
(BIN/WEAPON0.BIN), by the rules HoD itself used for its SotN clubs (sotn_sprites.convert_weapon), as a mod's data says
(resource recipe kind "rom-weapon", docs/research/ROM_ART_RECIPES.md 11). No mod's weapon is named here: the Shield
Rod's sprite is data too (hodlib/rom_art/shield_rod_sprite.json, run by the old kind sotn-rod-sprite).

  {"rom": "SLUS_00067", "slot": WEAPON0.BIN slot, "animations": the slot's WeaponAnimation records (overlay address,
   a number or "0x..."), "count": how many records, "template": a game sprite whose shape the output takes
   ("opd/weapon/ar/P_ARSW04.OPD", or "dlc:NN/data/..."), "page_header": a game .csr whose header the pages take,
   "palette": the palette name the template must name (optional), "sprite_id": 1-255, "package": official DLC NN
   (optional: the package whose weapon table holds the weapon's row; absent, the base game's folder)}
  -> new files P_ARSW<id>.OPD, T_ARSW<id>.CSR (and T_ARSW<id>B.CSR for a second page) in data/opd/weapon/ar/ of that
     package (or of the base game); the palette stays the template's (a game file).

  parse(p), rom_spec(p), outputs(p), package_folders(p), carried(p), run(p, disc, read)
"""
import re

from . import gamepaths
from . import sotn_sprites as ss


class RomWeaponError(ValueError):
    pass


def _need(cond, what):
    if not cond:
        raise RomWeaponError(what)


ROMS = {"SLUS_00067": {"source": "ps1-disc", "name": "Castlevania: Symphony of the Night (USA)",
                       "capability": "sotn-convert", "inputs": ("BIN/WEAPON0.BIN",)}}
AR = "data/opd/weapon/ar/"
MAX_SLOT = 63
MAX_COUNT = 8
GAME_RE = re.compile(r"(dlc:[0-9][0-9]/data/)?[A-Za-z0-9_\-]{1,64}(/[A-Za-z0-9_.\-]{1,64}){0,7}\Z")
NAME_RE = re.compile(r"[A-Za-z0-9_.\-]{1,32}\Z")
KEYS = ("rom", "slot", "animations", "count", "template", "page_header", "sprite_id")


def _whole(v, lo, hi):
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def _game(v, ext, what):
    _need(isinstance(v, str) and GAME_RE.match(v) and v.lower().endswith(ext) and
          not any(x in ("", ".", "..") for x in v.replace(":", "/").split("/")),
          "%s: a game file under data/ (\"opd/...\") or an official DLC's (\"dlc:NN/data/...\"), a %s" % (what, ext))
    if v.startswith("dlc:"):
        _need(int(v[4:6]) in gamepaths.OFFICIAL_NAMES, "%s: dlc:NN is an official DLC package" % what)
    return v


def parse(p):
    """rom-weapon params checked and normalised (RomWeaponError)."""
    _need(isinstance(p, dict), "params are an object")
    extra = sorted(set(p) - set(KEYS) - {"palette", "package"})
    _need(not extra, "unknown key(s) %s" % ", ".join(map(str, extra)))
    miss = [k for k in KEYS if k not in p]
    _need(not miss, "needs %s" % ", ".join(miss))
    _need(p["rom"] in ROMS, "rom is a game code the loader reads: %s" % ", ".join(
        "%s (%s)" % (k, v["name"]) for k, v in ROMS.items()))
    _need(_whole(p["slot"], 0, MAX_SLOT), "slot: a WEAPON0.BIN slot 0 to %d" % MAX_SLOT)
    _need(_whole(p["count"], 1, MAX_COUNT), "count: 1 to %d animation records" % MAX_COUNT)
    at = p["animations"]
    if isinstance(at, str) and re.fullmatch(r"0x[0-9A-Fa-f]{1,8}", at):
        at = int(at, 16)
    _need(_whole(at, ss.WEAPON_BASE, ss.WEAPON_BASE + ss.CODE_SIZE - 16 * p["count"]),
          "animations: an address in the slot's code (0x%X to 0x%X, a number or \"0x...\") with room for count "
          "16-byte records" % (ss.WEAPON_BASE, ss.WEAPON_BASE + ss.CODE_SIZE - 16))
    _need(_whole(p["sprite_id"], 1, 255), "sprite_id: 1 to 255")
    out = {"rom": p["rom"], "slot": p["slot"], "animations": at, "count": p["count"],
           "template": _game(p["template"], ".opd", "template"),
           "page_header": _game(p["page_header"], ".csr", "page_header"), "sprite_id": p["sprite_id"]}
    if "palette" in p:
        _need(isinstance(p["palette"], str) and NAME_RE.match(p["palette"]), "palette: a .col file name")
        out["palette"] = p["palette"]
    if "package" in p:
        _need(_whole(p["package"], 1, 99) and p["package"] in gamepaths.OFFICIAL_NAMES,
              "package: the official DLC package whose weapon table holds the weapon's row")
        out["package"] = p["package"]
    return out


def rom_spec(p):
    r = ROMS[p["rom"]]
    return {"kind": r["source"], "game_code": p["rom"], "inputs": r["inputs"], "fallback": False,
            "capability": r["capability"]}


def names(p):
    s = p["sprite_id"]
    return ("P_ARSW%02X.OPD" % s, "T_ARSW%02X.CSR" % s, "T_ARSW%02XB.CSR" % s)


def folder(p):
    return ("dlc:%02d/" % p["package"] if "package" in p else "") + AR


def outputs(p):
    """{name: ("file", game path, True)}: new files (the second page only when the sprite uses it)."""
    return {n: ("file", folder(p) + n, True) for n in names(p)}


def package_folders(p):
    return ()


def carried(p):
    return {}


def run(p, disc, read, carried_files=None):
    """{name: bytes}: the slot's frames shaped like the template (read(rel under data/ or dlc:NN/data/...))."""
    _need(disc is not None, "the recipe needs its disc")
    _need(not carried_files, "a ROM weapon recipe reads no file of the mod's")
    weapon0 = ss.check_disc(disc, ["BIN/WEAPON0.BIN"])["BIN/WEAPON0.BIN"]
    slot = ss.WeaponSlot(weapon0, p["slot"])
    _need(read(p["template"]) is not None, "the game's %s is missing" % p["template"])
    template = ss.read_opd(read, p["template"])
    if "palette" in p:
        _need(template.palette == p["palette"], "%s names %s, not %s" % (p["template"], template.palette, p["palette"]))
    opd, page, page_b = names(p)
    sp, used = ss.convert_weapon(slot, {"animations": p["animations"], "count": p["count"]}, template, [page, page_b])
    header = read(p["page_header"])
    _need(header is not None, "the game's %s is missing" % p["page_header"])
    hdr = header[:ss.CSR_HEADER]
    out = {[page, page_b][k]: ss.csr_bytes(hdr, 128, 128, slot.page(k)) for k in used}
    out[opd] = sp.to_bytes()
    return out
