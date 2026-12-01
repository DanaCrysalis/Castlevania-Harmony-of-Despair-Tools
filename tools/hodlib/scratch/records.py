"""A from-scratch enemy's records: its EnemyParam record built from defaults, its compendium name and text, its portrait.

The record layout is docs/research/ENEMY_DLLS.md 5.3. A custom enemy made from a base copies the base's record and
sets the editable fields (hodlib/customenemies.py); a from-scratch enemy has no base, so every field starts from the
defaults here. +0 (the enemy id) is read by nothing found, but a number past the official ones could overrun a table
sized for them, so it takes an id already in use (66, the first DLC id), as the design note recommends.
Names and descriptions go into text groups 9 and 10 of the package's text (entry k), and the portrait is
data/enemy/dictionary/enemy_<global index>.dds, exactly as for the other custom enemies.
"""
import struct

from .. import customenemies as ce

RECORD_ID = 66
DEFAULTS = {"hp": 20, "attack": 10, "defense": 0, "defense2": 0, "points": 50, "common": 0, "rare": 0, "soul": 0,
            "soul_chance": 0, "common_chance": 0, "rare_chance": 0}
PORTRAIT_SIZE = (384, 272)


def default_record():
    """A 0x60-byte record with every field at its from-scratch default (name, indices and the bestiary flag are set
    by make_record)."""
    r = bytearray(ce.RECORD)
    struct.pack_into(">I", r, 0x00, RECORD_ID)
    for k, (o, fmt) in ce.FIELDS.items():
        struct.pack_into(fmt, r, o, DEFAULTS[k])
    struct.pack_into(">H", r, 0x2E, 0xFFFF)
    struct.pack_into(">H", r, 0x4A, 0xFFFF)
    return r


def make_record(e, game_name, pkg, k, pictured):
    """The record of from-scratch enemy `e` (checked custom-enemy dict: hp, attack, ..., resist) as the k-th record of
    package pkg under game_name."""
    r = default_record()
    for key, (o, fmt) in ce.FIELDS.items():
        if key in e:
            struct.pack_into(fmt, r, o, e[key])
    if "resist" in e:
        struct.pack_into(">%dh" % ce.RESIST[1], r, ce.RESIST[0], *e["resist"])
    struct.pack_into(">H", r, 0x2A, k)                              # its bestiary text: entry k of the package's text
    struct.pack_into(">H", r, 0x4C, 1 if pictured else 0)
    struct.pack_into(">H", r, 0x4E, ce.compendium_number(pkg, k))
    r[0x50:0x60] = game_name.encode("ascii").ljust(16, b"\0")
    return r


def portrait_dds(png_path):
    """A picture (PNG/JPG) -> the compendium portrait (384x272, 32-bit with alpha), as the editor makes them."""
    return ce._portrait(None, None, png_path)


def portrait_dds_ok(blob):
    """(M4e) bytes are a compendium portrait as portrait_dds makes them: a 384x272 32-bit A8R8G8B8 DDS of one level
    and nothing more (a share pack's portrait.dds is checked with this before it is installed)."""
    from .. import dds
    try:
        if not isinstance(blob, (bytes, bytearray)) or len(blob) < 128:
            return False
        hd = dds.header(blob)
        size = struct.unpack_from("<I", blob, 4)[0]
    except (ValueError, struct.error):
        return False
    w, h = PORTRAIT_SIZE
    return (size == 124 and (hd["width"], hd["height"]) == (w, h) and hd["mips"] == 1 and hd["pf_flags"] == 0x41
            and hd["bits"] == 32 and tuple(hd["masks"]) == (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
            and len(blob) == 128 + w * h * 4)
