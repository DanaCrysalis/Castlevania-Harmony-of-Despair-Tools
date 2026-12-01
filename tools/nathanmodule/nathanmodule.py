"""Nathan's DSS as module code (CVHDmods Nathan port, step N3; docs/research/NATHAN_PORT.md 2.3, 2.7, 4.4).

The C++ in src/ (from Dana's mods/nathan/src: nathan_dss.cpp as nathan_module.cpp and his guest headers, with the
port's changes listed at the top of nathan_module.cpp) is compiled into Nathan's host library
harmonyrecomp_dlltest12.dll by hodlib/playermodule.build as an extra source, over the module's generated functions.

It includes generated headers that are made where the module is built, never shipped:
  - nathan_dss_assets.h, nathan_all_dss_assets.h, nathan_salamander_assets.h, nathan_card_swap_assets.h,
    nathan_uranus_assets.h: hodlib/cotm_dss_art.build's report["headers"] (the player's CotM ROM and DLC);
  - nathan_tackle_assets.h: hodlib/cotm_nathan.body_sprite's report["headers"];
  - nathan_dss_balance.h: written here from Dana's balance config (config/nathan_dss_balance.json), carried below
    as constants (balance_header()).

extra(headers) gives playermodule.build's `extra` argument: the source, the include folders and the defines.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
SOURCES = (os.path.join(SRC, "nathan_module.cpp"),)
ART_HEADERS = ("nathan_dss_assets.h", "nathan_all_dss_assets.h", "nathan_salamander_assets.h",
               "nathan_card_swap_assets.h", "nathan_uranus_assets.h")
BODY_HEADERS = ("nathan_tackle_assets.h",)
BALANCE_HEADER = "nathan_dss_balance.h"
HEADERS = ART_HEADERS + BODY_HEADERS + (BALANCE_HEADER,)

# X1: the two guest stubs (a blr each) in the module's .nathan section, after Dana's code (which ends at +0x150 of the
# 0x200-byte section); their host bodies are nathan_module.cpp's sub_836EC160 / sub_836EC170 (kStubPrepare,
# kStubAttack in src/nathan_uranus_guest.h). At the module's image base 0x836C0000 only (Dana's code names module
# addresses as constants).
IMAGE_BASE = 0x836C0000
NATHAN_SECTION_RVA = 0x2C000
STUBS = ((0x836EC160, "X1: the DSS colliders' prepare method (nathan_module.cpp)"),
         (0x836EC170, "X1: the DSS colliders' attack method (nathan_module.cpp)"))
BLR = bytes.fromhex("4E800020")

# ---- Dana's config/nathan_dss_balance.json (CVHDmods), carried as it is ("scale", "pair_level", "pass_through",
# "cotm_costs", "tackle", "mp_regen"); his tools/nathan_dss_balance.py write_header() turns it into the header.
SCALE = 0.25
PAIR_DAMAGE_AT_MAX, PAIR_HEALING_AT_MAX, PAIR_BONUS_AT_MAX = 2.0, 2.0, 2.0
#            Salamander Serpent Mandragora Golem Cockatrice Manticore Griffin Thunderbird Unicorn BlackDog
PASS_THROUGH = (
    ("Diana", (False, True, False, True, False, False, True, True, True, True)),
    ("Apollo", (False, False, True, True, False, True, True, True, False, True)),
    ("Saturn", (False,) * 10),
)
COTM_COSTS = (
    ("Mercury", (6, 2, 6, 8, 6, 6, 10, 10, 20, 40)),
    ("Mars", (8, 4, 10, 4, 12, 8, 16, 16, 32, 32)),
    ("Diana", (32, 64, 96, 16, 16, 16, 128, 12, 48, 32)),
    ("Apollo", (20, 20, 40, 30, 60, 10, 60, 80, 80, 120)),
    ("Saturn", (4, 4, 4, 4, 6, 8, 8, 16, 32, 4)),
    ("Uranus", (160, 120, 100, 100, 200, 80, 100, 200, 100, 100)),
    ("Crash", (40, 60, 80, 100, 60, 80, 60)),
)
TACKLE = {"mp": 15, "power": 1.75, "speed_walks": 4.0, "dash_seconds": 0.35, "hit_half_width": 18,
          "hit_half_height": 22, "hit_ahead": 14}
MP_REGEN_PER_SECOND = 2.0


class NathanModuleError(ValueError):
    pass


def cost(value, scale=SCALE):
    """Dana's per-use cost: max(1, ceil(value x scale)) for a positive ROM cost, else 0."""
    return max(1, math.ceil(value * scale)) if value > 0 else 0


def balance_header():
    """nathan_dss_balance.h, line for line as Dana's write_header() makes it from his config."""
    rows = ["#pragma once", "// Generated from modding/nathan_dss_balance.json; do not hand-edit.",
            "// ROM costs retained in JSON; runtime values are adapted to HoD.", "namespace harmony::nathan {",
            "constexpr float kDssUpkeepScale=%sf;" % SCALE]
    for v, name in ((PAIR_DAMAGE_AT_MAX, "kPairDamageAtMax"), (PAIR_HEALING_AT_MAX, "kPairHealingAtMax"),
                    (PAIR_BONUS_AT_MAX, "kPairBonusAtMax")):
        rows.append("constexpr float %s=%rf;" % (name, float(v)))
    for action, flags in PASS_THROUGH:
        rows.append("constexpr bool k%sPassThrough[10]={%s};" % (action, ",".join("true" if f else "false"
                                                                               for f in flags)))
    for name, values in COTM_COSTS:
        variable = "k" + name + ("Cost" if name in ("Uranus", "Crash") else "Mp")
        rows.append("constexpr float %s[%d]={%s};" % (variable, len(values), ",".join(str(cost(v)) for v in values)))
    t = TACKLE
    rows += ["constexpr uint32_t kTackleArt=11, kTackleMotion=193; // global Martial Art index (base has 0..10); "
             "unused motion",
             "constexpr float kTackleMp=%rf, kTacklePower=%rf, kTackleSpeedWalks=%rf, kTackleDashSeconds=%rf;"
             % (float(t["mp"]), float(t["power"]), float(t["speed_walks"]), float(t["dash_seconds"])),
             "constexpr int kTackleHalfWidth=%d, kTackleHalfHeight=%d, kTackleAhead=%d;"
             % (t["hit_half_width"], t["hit_half_height"], t["hit_ahead"])]
    rows += ["constexpr float kMpRegenPerSecond=%rf; // natural MP regeneration (stats +0x2C)"
             % float(MP_REGEN_PER_SECOND)]
    rows += ["}"]
    return "\n".join(rows) + "\n"


def headers(art_headers, body_headers):
    """{name: text} of every generated header the module includes, from cotm_dss_art.build's report["headers"]
    (art_headers) and cotm_nathan.body_sprite's report["headers"] (body_headers), plus the balance header."""
    out = {}
    for names, given, what in ((ART_HEADERS, art_headers, "the DSS art build"),
                               (BODY_HEADERS, body_headers, "the body sprite build")):
        for n in names:
            text = (given or {}).get(n)
            if not isinstance(text, str) or "namespace harmony::nathan" not in text:
                raise NathanModuleError("%s gave no %s" % (what, n))
            out[n] = text
    out[BALANCE_HEADER] = balance_header()
    return out


def write_headers(folder, texts):
    """Write the headers (headers()) into folder, LF endings; returns the folder."""
    os.makedirs(folder, exist_ok=True)
    for n in HEADERS:
        if n not in texts:
            raise NathanModuleError("no %s" % n)
        with open(os.path.join(folder, n), "w", encoding="utf-8", newline="\n") as f:
            f.write(texts[n])
    return folder


def patch_stubs(xex, image_base=IMAGE_BASE):
    """The module bytes codegen reads, with the X1 stubs' blr written into .nathan's free tail (refused unless those
    words are zero, i.e. Dana's code still ends before them). Only codegen reads these bytes: the stubs' bodies are
    host code, and the guest module the game loads is not changed."""
    if image_base != IMAGE_BASE:
        raise NathanModuleError("Nathan's module code names its own addresses for image base 0x%08X" % IMAGE_BASE)
    from hodlib import playermodule   # (tools/ on sys.path, as for every hodlib user)
    secs = playermodule.pe_sections(xex)
    if ".nathan" not in secs:
        raise NathanModuleError("the module has no .nathan section")
    va, size = secs[".nathan"]
    raw = _raw_offset(xex, ".nathan")
    out = bytearray(xex)
    for addr, _ in STUBS:
        rva = addr - image_base
        if not (va <= rva and rva + 4 <= va + size):
            raise NathanModuleError("stub 0x%08X is outside .nathan" % addr)
        at = raw + rva - va
        if out[at:at + 4] not in (b"\0\0\0\0", BLR):
            raise NathanModuleError("the .nathan bytes at 0x%08X are in use" % addr)
        out[at:at + 4] = BLR
    return bytes(out)


def _raw_offset(xex, name):
    """File offset of a section's first byte in a plain XEX2 (the PE image starts at the header's image offset)."""
    import struct
    pe = struct.unpack_from(">I", xex, 8)[0]
    if xex[pe:pe + 2] != b"MZ":
        raise NathanModuleError("not a plain XEX2 (no PE image at 0x%X)" % pe)
    nt = pe + struct.unpack_from("<I", xex, pe + 0x3C)[0]
    count = struct.unpack_from("<H", xex, nt + 6)[0]
    opt = struct.unpack_from("<H", xex, nt + 20)[0]
    sec = nt + 24 + opt
    for i in range(count):
        s = sec + i * 40
        if xex[s:s + 8].rstrip(b"\0").decode("ascii", "replace") == name:
            return pe + struct.unpack_from("<I", xex, s + 12)[0]   # (a plain XEX2's image is laid out by address)
    raise NathanModuleError("no %s section" % name)


def extra(header_folder):
    """playermodule.build's `extra`: Nathan's source, the include folders (src/ and the generated headers) and the
    header define, the forced stub functions and the codegen byte patch."""
    gone = [os.path.basename(s) for s in SOURCES if not os.path.isfile(s)]
    if gone or not os.path.isdir(SRC):
        raise NathanModuleError("these tools lack Nathan's module code (%s): reinstall the tools"
                                % ", ".join(gone or ["nathanmodule/src"]))
    missing = [n for n in HEADERS if not os.path.isfile(os.path.join(header_folder, n))]
    if missing:
        raise NathanModuleError("the generated headers lack %s" % ", ".join(missing))
    return {"sources": list(SOURCES), "includes": [SRC, header_folder], "header_define": "NATHAN_MODULE_HEADER",
            "functions": STUBS, "patch": patch_stubs}
