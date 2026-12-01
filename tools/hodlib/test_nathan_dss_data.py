"""The HoD proxy's Nathan DSS files (hodlib/nathan_dss_data.py): nathan-dss.dat and nathan-dss.txt.

  .venv/Scripts/python.exe -I tools/hodlib/test_nathan_dss_data.py
Synthetic checks always: the module's rules against tools/hodproxy/nathan.h (its keys, ranges, list and constant
order, read from the header), a round trip, section sizes and every refusal. With Dana's repo (read, never run):
PAIR_MENU_MP and CRASH_COST derived again from his nathan_cards.py, nathan_dss_balance.py and
config/nathan_dss_balance.json. With the Circle of the Moon ROM and the other inputs test_cotm_dss_art.py uses: the
data file of the real DSS art build (a few seconds), every value equal to report["proxy"]. Nothing is written.
"""
import ast
import copy
import hashlib
import json
import math
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from hodlib import nathan_dss_data as nd  # noqa: E402

NATHAN_H = os.path.join(TOOLS, "hodproxy", "nathan.h")
DANA_NATHAN = os.path.join(REPO, "work", "cvhdmods_dl", "x", "CVHDmods-main", "mods", "nathan")
FAILS = []
E = nd.NathanDssError


def check(ok, what):
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def raises(fn, what, text="", kind=E):
    try:
        fn()
    except kind as e:
        check(text in str(e), "%s (%s)" % (what, e))
        return
    except Exception as e:  # noqa: BLE001
        check(False, "%s: %s instead of %s (%s)" % (what, type(e).__name__, kind.__name__, e))
        return
    check(False, "%s: nothing raised" % what)


def walk(b):
    """The section table of a .dat: [(id, offset, length)]."""
    out, at = [], 12
    for _ in range(struct.unpack_from("<I", b, 8)[0]):
        sid, n = struct.unpack_from("<II", b, at)
        out.append((sid, at + 8, n))
        at += 8 + n
    return out, at


def section_sizes(p):
    """What each section's length must be for report["proxy"] p."""
    lists = 4 + sum(8 + 8 * len(p[n]) for n in nd.POSE_LISTS)
    return {1: 200, 2: 28, 3: 60, 4: p["kBaseFrames"], 5: 4 * p["kBaseFrames"], 6: 4 + 4 * len(p["SalamanderBody"]),
            7: lists, 8: 8 * len(p["kAllPoses"]), 9: 12 * len(p["kAllSequences"]), 10: 64 * len(p["kAllFx"]),
            11: 64 * len(p["kAllBody"]), 12: 208, 13: 52, 14: 16 * len(p["kBlackDogAuraBounds"]), 15: 89600}


def same_as_proxy(got, p):
    """read_data() output against report["proxy"] p: [names that differ]."""
    a, bad = got["art"], []
    if a is None:
        return ["no art (%s)" % got["art_why"]]
    pairs = [("constants", a["c"], [p[n] for n in nd.CONSTANTS]),
             ("kSummonOpacity", a["summon_opacity"], struct.unpack("<f", struct.pack("<f", p["kSummonOpacity"]))[0]),
             ("kBodyTintable", a["tintable"], [int(x) for x in p["kBodyTintable"]]),
             ("kBodyEffects", a["effects"], p["kBodyEffects"]),
             ("SalamanderBody", a["salamander"], sorted(p["SalamanderBody"])),
             ("kAllPoses", [list(x) for x in a["all_poses"]], p["kAllPoses"]),
             ("kAllSequences", [list(x) for x in a["seqs"]], p["kAllSequences"]),
             ("kAllFx", a["fx"], p["kAllFx"]), ("kAllBody", a["body"], p["kAllBody"]),
             ("kWindSlashes", a["wind"], [x for w in p["kWindSlashes"] for r in w for x in r]),
             ("kWindChargeFrames", a["wind_charge"], p["kWindChargeFrames"]),
             ("kSummonEffects", a["summon_effects"], p["kSummonEffects"]),
             ("kMovingShieldFrames", a["shield"], p["kMovingShieldFrames"]),
             ("kBlackDogAuraBounds", [list(x) for x in a["aura_bounds"]], p["kBlackDogAuraBounds"]),
             ("kSummonCores", [list(x) for x in a["cores"]], [list(c) for row in p["kSummonCores"] for c in row])]
    pairs += [(n, [list(x) for x in a["lists"][i + 1]], p[n]) for i, n in enumerate(nd.POSE_LISTS)]
    for name, x, y in pairs:
        if json.dumps(x) != json.dumps(y):
            bad.append(name)
    return bad


# =========================================================================== nathan.h's rules, read from it

def _num(expr):
    expr = expr.strip()
    if not re.fullmatch(r"[0-9a-fA-FxX.\s+\-eu]+", expr):
        raise ValueError("not a number: %r" % expr)
    return eval(re.sub(r"(?<=[0-9a-fA-F])u\b", "", expr), {"__builtins__": {}})   # (our own header's literals)


def header_rules():
    """nathan.h -> (kKeys, {key: (lo, hi, whole, required, default)}, list names, constant names)."""
    h = open(NATHAN_H, encoding="utf-8").read()
    keys = re.findall(r'"(\w+)"', re.search(r"const char\* const kKeys\[\] = \{(.*?)\};", h, re.S).group(1))
    rules = {}
    for m in re.finditer(r"need\(id, s, kKeys, (\d+), ([^,]+), ([^,]+), true\)", h):
        rules[keys[int(m.group(1))]] = (_num(m.group(2)), _num(m.group(3)), True, True, None)
    for m in re.finditer(r"opt\(id, s, kKeys, (\d+), ([^,]+), ([^,]+), ([^,)]+)(, true)?\)", h):
        rules[keys[int(m.group(1))]] = (_num(m.group(2)), _num(m.group(3)), bool(m.group(5)), False, _num(m.group(4)))
    lists = re.findall(r"kList(\w+?)(?: = 1)?[,\s]", re.search(r"enum : uint32_t \{ (kListJupiterFire.*?) \};", h,
                                                                 re.S).group(1))
    consts = re.findall(r"kC(\w+)", re.search(r"enum : int \{ (kCBaseFrames.*?) \};", h, re.S).group(1))
    return keys, rules, lists, consts, h


def rules_checks():
    keys, rules, lists, consts, h = header_rules()
    ours = [s[0] for s in nd.SETTINGS]
    check(keys == ours, "nathan-dss.txt keys in nathan.h kKeys order (%d keys)%s" % (
        len(keys), "" if keys == ours else ": %s vs %s" % (keys, ours)))
    bad = []
    for key, dana, lo, hi, whole, required, _what, _where in nd.SETTINGS:
        r = rules.get(key)
        if r is None or r[:4] != (lo, hi, whole, required) or (not required and r[4] != dana):
            bad.append("%s: header %s, ours %s" % (key, r, (lo, hi, whole, required, dana)))
    check(not bad and len(rules) == len(keys), "every key's range, whole rule, required flag and default as nathan.h "
          "ready()%s" % ("; differ: %s" % bad if bad else ""))
    names = [n[1:] for n in nd.POSE_LISTS]
    check(lists == names, "section 7 list ids in nathan.h's kList order (%d lists)" % len(names))
    alias = {"SalamanderFirst": "SalamanderArtFirst", "SummonBeam": "SummonBeamFrame"}
    check([alias.get(c, c) for c in consts] == [n[1:] for n in nd.CONSTANTS],
          "section 3 constants in nathan.h's kC order (kCSalamanderFirst = kSalamanderArtFirst, kCSummonBeam = "
          "kSummonBeamFrame)")
    check('memcmp(d.data(), "HODNTD1\\0", 8)' in h and "d.size() < (1u << 22)" in h and nd.MAX_FILE == 1 << 22 and
          "count <= 4096" in h and nd.MAX_LIST == 4096 and "kSummonCoreRows = 10, kSummonCoreTicks = 448" in h,
          "magic, file limit, list limit and core shape as nathan.h")
    check("len != 200" in h and "len != 28" in h and "len == 4 * kNumConstants + 4" in h and
          "len == 52 * 4" in h and "len == 13 * 4" in h and "kSummonCoreRows * kSummonCoreTicks * 20" in h,
          "the fixed section sizes as nathan.h (200, 28, 60, 208, 52, 89600)")


# =========================================================================== a small valid proxy report

def small_proxy():
    end = 120
    p = {"kBaseFrames": 4, "kGoldPalette": 16, "kWhitePalette": 80, "kCostumePalette": 96, "kGoldLevels": 64,
         "kWhiteLevels": 16, "kCastSlot": 35, "kAllDssFirst": 60, "kAllDssBodyFirst": 100, "kAllDssEnd": end,
         "kSalamanderArtFirst": 50, "kCardArtFirst": 5, "kSummonBeamFrame": 45, "kSummonEffectFrames": 3,
         "kSummonOpacity": 0.72, "kBodyTintable": [True, False, True, True],
         "kBodyEffects": [nd.NONE, 7, nd.NONE, 8], "SalamanderBody": [55, 52],
         "kAllPoses": [[60, 2], [61, 3], [62, 0]], "kAllSequences": [[0, 0, 0], [0, 3, 4], [1, 2, 1]],
         "kAllFx": [[1] * 16, list(range(16))], "kAllBody": [[2] * 16],
         "kWindSlashes": [[[70 + a + b + c for c in range(4)] for b in range(4)] for a in range(3)],
         "kWindChargeFrames": [80, 81, 82, 83], "kSummonEffects": [90 + k for k in range(10)],
         "kMovingShieldFrames": [46, 47, 48], "kBlackDogAuraBounds": [[-3, -40, 5, 2]] * 7,
         "kSummonCores": [[[0, 0, 0, 256, 256]] * 400 + [[44, -68, 12, 300, 128]] * 48 for _ in range(10)],
         "kMarsSlots": [1, 2], "frames": end}   # (extra keys are left alone)
    for i, n in enumerate(nd.POSE_LISTS):
        p[n] = [[10 + i, 2]] * (7 if n == "kBlackDogAura" else 1 + i % 3)
    return p


def synthetic():
    rules_checks()
    p = small_proxy()
    b = nd.data_bytes(p)
    table, end = walk(b)
    check(b[:8] == nd.MAGIC and [s for s, _o, _n in table] == list(range(1, 16)) and end == len(b),
          "nathan-dss.dat: magic, sections 1..15 in order, nothing after them (%d bytes)" % len(b))
    sizes = section_sizes(p)
    check(all(n == sizes[s] for s, _o, n in table), "every section's length (%s)" % {s: n for s, _o, n in table})
    got = nd.read_data(b)
    check(got["menu_mp"] == list(nd.PAIR_MENU_MP) and got["crash_cost"] == list(nd.CRASH_COST),
          "sections 1-2 read back as PAIR_MENU_MP and CRASH_COST")
    bad = same_as_proxy(got, p)
    check(not bad, "sections 3-15 read back as the report's values%s" % ("; differ: %s" % bad if bad else ""))
    sec = {s: b[o:o + n] for s, o, n in table}
    check(sec[3][:4] == struct.pack("<I", 4) and sec[3][56:] == struct.pack("<f", 0.72) and
          sec[4] == b"\x01\x00\x01\x01" and sec[5][:4] == b"\xff\xff\xff\xff" and
          sec[6] == struct.pack("<3I", 2, 55, 52) and sec[7][:12] == struct.pack("<3I", 28, 1, 1) and
          sec[15][-20:] == struct.pack("<IiiII", 44, -68, 12, 300, 128) and
          sec[14][:16] == struct.pack("<4i", -3, -40, 5, 2),
          "the bytes as the format says (constants, tintable u8, NONE, Salamander count, list header, signed cores and "
          "bounds)")
    check(nd.data_bytes(p) == b and nd.data_bytes(copy.deepcopy(p)) == b, "the same report gives the same bytes")
    custom = nd.data_bytes(p, menu_mp=[7] * 100, crash_cost=[1.5] * 7)
    check(nd.read_data(custom)["menu_mp"] == [7] * 100 and nd.read_data(custom)["crash_cost"] == [1.5] * 7,
          "other balance numbers are written as given")
    check(len(nd.PAIR_MENU_MP) == 100 and nd.PAIR_MENU_MP[90] == 0 and nd.PAIR_MENU_MP[95] == 0 and
          all(1 <= v <= 50 for k, v in enumerate(nd.PAIR_MENU_MP) if k not in (90, 95)) and
          nd.PAIR_MENU_MP[50:60] == (5, 5, 10, 8, 15, 3, 15, 20, 20, 30) and
          nd.PAIR_MENU_MP[80:90] == (40, 30, 25, 25, 50, 20, 25, 50, 25, 25) and nd.CRASH_COST[3] == 25,
          "PAIR_MENU_MP and CRASH_COST pass Dana's own checks (verify_nathan_mp_balance.py:22-35, "
          "verify_nathan_dss.cpp:702, verify_nathan_all_dss.inc:147)")

    # refusals of the writer: shapes, types, ranges
    def bad_with(change, what, text):
        q = copy.deepcopy(p)
        change(q)
        raises(lambda: nd.data_bytes(q), what, text)
    bad_with(lambda q: q.pop("kAllFx"), "a missing report value is refused", "no kAllFx")
    bad_with(lambda q: q.update(kBaseFrames=True), "a true/false constant is refused", "kBaseFrames")
    bad_with(lambda q: q.update(kCastSlot=-1), "a negative constant is refused", "kCastSlot")
    bad_with(lambda q: q.update(kCastSlot=1 << 32), "a constant past u32 is refused", "kCastSlot")
    bad_with(lambda q: q.update(kSummonOpacity=1.5), "an opacity above 1 is refused", "kSummonOpacity")
    bad_with(lambda q: q.update(kSummonOpacity=float("nan")), "a NaN opacity is refused", "kSummonOpacity")
    bad_with(lambda q: q["kBodyTintable"].__setitem__(1, 2), "a tintable value other than true/false is refused",
             "kBodyTintable")
    bad_with(lambda q: q["kBodyEffects"].__setitem__(1, 7.0), "a fractional frame is refused", "kBodyEffects[1]")
    bad_with(lambda q: q["kAllFx"][1].pop(), "a kAllFx row of 15 is refused", "kAllFx[1] has 15")
    bad_with(lambda q: q["kAllBody"][0].append(3), "a kAllBody row of 17 is refused", "kAllBody[0] has 17")
    bad_with(lambda q: q["kAllPoses"][0].append(1), "a pose of three numbers is refused", "kAllPoses[0]")
    bad_with(lambda q: q["kAllSequences"][2].__setitem__(2, -1), "a negative sequence tick count is refused",
             "kAllSequences[2]")
    bad_with(lambda q: q["kWindSlashes"].pop(), "kWindSlashes not [3][4][4] is refused", "kWindSlashes")
    bad_with(lambda q: q["kWindSlashes"][1][2].pop(), "a short kWindSlashes row is refused", "kWindSlashes[1][2]")
    bad_with(lambda q: q["kWindChargeFrames"].pop(), "three wind charge frames are refused", "kWindChargeFrames")
    bad_with(lambda q: q["kSummonEffects"].append(91), "eleven summon effects are refused", "kSummonEffects")
    bad_with(lambda q: q["kMovingShieldFrames"].pop(), "two moving shield frames are refused", "kMovingShieldFrames")
    bad_with(lambda q: q["kBlackDogAuraBounds"].__setitem__(0, [1 << 31, 0, 0, 0]), "an aura bound past i32 is refused",
             "kBlackDogAuraBounds[0]")
    bad_with(lambda q: q["kSummonCores"].pop(), "nine core rows are refused", "kSummonCores")
    bad_with(lambda q: q["kSummonCores"][3].pop(), "447 core ticks are refused", "kSummonCores[3]")
    bad_with(lambda q: q["kSummonCores"][2].__setitem__(5, [1, 2, 3, 4]), "a core of four numbers is refused",
             "kSummonCores[2][5]")
    bad_with(lambda q: q["kSummonCores"][2].__setitem__(5, [0, 0, 0, -1, 256]), "a negative core sx is refused (u32)",
             "kSummonCores[2][5] sx/sy")
    bad_with(lambda q: q["kSummonCores"][2].__setitem__(5, [0, -(1 << 31) - 1, 0, 256, 256]),
             "a core x past i32 is refused", "kSummonCores[2][5] x/y")
    bad_with(lambda q: q.update(kCrashRock=[]), "an empty pose list is refused (the proxy needs all 28)",
             "kCrashRock has 0 poses")
    bad_with(lambda q: q.update(kCrashRock=[[10, 1]] * 4097), "a pose list of 4097 is refused (nathan.h: 4096)",
             "4097 poses")
    bad_with(lambda q: q.update(SalamanderBody="12"), "a SalamanderBody that is not a list is refused", "not a list")
    raises(lambda: nd.data_bytes("x"), "a report that is not a dict is refused", "not a dict")
    # refusals by the proxy's own art_check rules (the file would load without art)
    for change, what, text in (
            (lambda q: q["kBodyEffects"].__setitem__(1, 120), "a body effect frame at kAllDssEnd", "body effect"),
            (lambda q: q["kBodyEffects"].pop(), "kBodyEffects shorter than kBaseFrames", "kBaseFrames long"),
            (lambda q: q["kBodyTintable"].append(True), "kBodyTintable longer than kBaseFrames", "kBaseFrames long"),
            (lambda q: q["SalamanderBody"].append(500), "a Salamander body frame outside the sprite", "Salamander"),
            (lambda q: q["kDianaFire"].__setitem__(0, [999, 1]), "a pose list frame outside", "pose list frame"),
            (lambda q: q["kAllPoses"].__setitem__(1, [130, 1]), "a kAllPoses frame outside", "kAllPoses frame"),
            (lambda q: q["kAllSequences"].__setitem__(2, [2, 2, 1]), "a sequence past kAllPoses", "runs past"),
            (lambda q: q["kWindSlashes"][2][3].__setitem__(3, 120), "a wind frame outside", "wind frame"),
            (lambda q: q["kWindChargeFrames"].__setitem__(0, 120), "a wind charge frame outside", "wind charge"),
            (lambda q: q["kSummonEffects"].__setitem__(9, 118), "a summon effect running out of the sprite",
             "summon effect"),
            (lambda q: q["kMovingShieldFrames"].__setitem__(0, 121), "a shield frame outside", "moving shield"),
            (lambda q: q.update(kBlackDogAuraBounds=q["kBlackDogAuraBounds"][:6]), "six aura bounds", "Black Dog"),
            (lambda q: q.update(kBlackDogAura=q["kBlackDogAura"][:6]), "six aura poses", "Black Dog"),
            (lambda q: q["kSummonCores"][9].__setitem__(447, [120, 0, 0, 256, 256]), "a core frame outside",
             "core frame"),
            (lambda q: q.update(kAllDssEnd=65536), "kAllDssEnd 65536", "section 3"),
            (lambda q: q.update(kBaseFrames=0, kBodyTintable=[], kBodyEffects=[]), "kBaseFrames 0", "section 3"),
            (lambda q: q.update(kGoldLevels=0), "no gold levels", "section 3"),
            (lambda q: q.update(kWhiteLevels=256), "256 white levels", "section 3"),
            (lambda q: q.update(kGoldPalette=200), "gold rows past 256", "section 3"),
            (lambda q: q.update(kCostumePalette=161), "costume rows past 256", "section 3"),
            (lambda q: q.update(kSummonEffectFrames=449), "449 summon effect frames", "section 3"),
            (lambda q: q.update(kCardArtFirst=81), "card art running past the sprite", "section 3"),
            (lambda q: q.update(kAllDssBodyFirst=59), "kAllDssBodyFirst below kAllDssFirst", "section 3"),
            (lambda q: q.update(kSummonBeamFrame=120), "the beam frame outside", "section 3"),
            # (nathan.h sums these in 64 bits: a u32 sum would wrap to 0 and pass)
            (lambda q: q.update(kGoldPalette=(1 << 32) - 64), "gold rows summing to 2^32", "section 3"),
            (lambda q: q.update(kWhitePalette=(1 << 32) - 16), "white rows summing to 2^32", "section 3"),
            (lambda q: q.update(kCostumePalette=(1 << 32) - 96), "costume rows summing to 2^32", "section 3"),
            (lambda q: q.update(kCardArtFirst=(1 << 32) - 39), "card art summing to 2^32", "section 3"),
            (lambda q: q.update(kCardArtFirst=(1 << 32) - 1), "card art at u32's last value", "section 3"),
            (lambda q: q["kSummonEffects"].__setitem__(0, (1 << 32) - 2), "a summon effect summing to 2^32",
             "summon effect")):
        bad_with(change, "%s is refused, as nathan.h art_check()" % what, text)
    # wrong types are NathanDssError, never TypeError/OverflowError
    bad_with(lambda q: q.update(kBodyEffects=5), "a kBodyEffects that is not a list is refused", "kBodyEffects is not")
    bad_with(lambda q: q.update(kBodyEffects=None), "a kBodyEffects of None is refused", "kBodyEffects is not")
    bad_with(lambda q: q.update(kBodyTintable=[[1], 0, 1, 1]), "a tintable list inside the list is refused",
             "kBodyTintable")
    bad_with(lambda q: q.update(kAllFx=7), "a kAllFx that is not a list is refused", "kAllFx is not")
    bad_with(lambda q: q["kSummonCores"][0].__setitem__(0, 5), "a core that is not a list is refused",
             "kSummonCores[0][0]")
    bad_with(lambda q: q.update(kWindSlashes=[1, 2, 3]), "kWindSlashes rows that are not lists are refused",
             "kWindSlashes[0]")
    raises(lambda: nd.data_bytes(p, crash_cost=[1e39] + [1] * 6), "a crash cost too big for f32 is refused", "cost 0")
    raises(lambda: nd.data_bytes(p, crash_cost=[-1e39] + [1] * 6), "a crash cost too small for f32 is refused",
           "cost 0")
    raises(lambda: nd.data_bytes(p, crash_cost=["1"] + [1] * 6), "a crash cost given as text is refused", "cost 0")
    raises(lambda: nd.data_bytes(p, crash_cost=5), "crash costs that are not a list are refused", "7 numbers")
    raises(lambda: nd.data_bytes(p, menu_mp=5), "menu MP that is not a list is refused", "not a list")
    raises(lambda: nd.read_data("HODNTD1"), "read_data of text is refused", "must be bytes")
    raises(lambda: nd.parse_settings(None), "parse_settings of None is refused", "text or bytes")
    # the write-back check compares every section (a reader that got any one value wrong is caught)
    real_read = nd.read_data
    good = real_read(b)
    keys = sorted(k for k in good["art"] if k != "have") + ["menu_mp", "crash_cost"]
    missed = []
    for key in keys:
        def spoiled(data, key=key):
            got = copy.deepcopy(real_read(data))
            where = got if key in ("menu_mp", "crash_cost") else got["art"]
            v = where[key]
            if key == "summon_opacity":
                where[key] = struct.unpack("<f", struct.pack("<f", v + 1e-3))[0]
            elif key == "lists":
                v[5] = v[5] + [(11, 2)]
            elif key == "c":
                v[13] += 1
            else:
                where[key] = list(v) + [v[0]]
            return got
        nd.read_data = spoiled
        try:
            nd.data_bytes(p)
            missed.append(key)
        except E as e:
            if key not in str(e):
                missed.append("%s (%s)" % (key, e))
        finally:
            nd.read_data = real_read
    check(not missed and len(keys) == 18, "the write-back check sees a wrong read-back of every section (%d: %s)%s" % (
        len(keys), ", ".join(keys), "; missed: %s" % missed if missed else ""))
    q = copy.deepcopy(p)
    q["kSummonCores"][0][0] = [0, 5, 5, 0, 0]
    check(nd.read_data(nd.data_bytes(q))["art"] is not None, "frame 0 (no core) passes whatever the frame range")
    raises(lambda: nd.data_bytes(p, menu_mp=[1] * 99), "99 menu MP values are refused", "99 entries")
    raises(lambda: nd.data_bytes(p, menu_mp=[65536] + [1] * 99), "a menu MP past u16 is refused", "the pair menu MP[0]")
    raises(lambda: nd.data_bytes(p, crash_cost=[1000] + [1] * 6), "a crash cost of 1000 is refused", "cost 0")
    raises(lambda: nd.data_bytes(p, crash_cost=[float("inf")] + [1] * 6), "an infinite crash cost is refused", "cost 0")
    raises(lambda: nd.data_bytes(p, crash_cost=[1] * 6), "six crash costs are refused", "7 numbers")

    # read_data as nathan.h read_data()
    raises(lambda: nd.read_data(b"HODNTD2\0" + b[8:]), "another magic turns the feature off", "not a HODNTD1")
    raises(lambda: nd.read_data(b[:11]), "a file shorter than its header turns the feature off", "not a HODNTD1")
    raises(lambda: nd.read_data(b[:12] + b[12:16]), "a file ending inside the section table", "section table")
    raises(lambda: nd.read_data(b[:-1]), "a section past the end of the file", "section 15 runs past")
    one = bytearray(b)
    struct.pack_into("<I", one, 16, 198)
    raises(lambda: nd.read_data(bytes(one)), "section 1 of 198 bytes", "not 200")
    _s, o2, _n = table[1]
    two = bytearray(b)
    struct.pack_into("<f", two, o2, -1)
    raises(lambda: nd.read_data(bytes(two)), "a negative crash cost in the file", "crash cost 0")
    no2 = bytearray(nd.MAGIC + struct.pack("<I", 1)) + b[12:12 + 8 + 200]
    raises(lambda: nd.read_data(bytes(no2)), "a file without section 2", "lacks section 2")
    extra = bytearray(nd.MAGIC + struct.pack("<I", 16)) + b[12:] + struct.pack("<II", 99, 3) + b"abc"
    got = nd.read_data(bytes(extra))
    check(got["art"] is not None and not same_as_proxy(got, p), "an unknown section is skipped")
    only = bytearray(nd.MAGIC + struct.pack("<I", 2)) + b[12:12 + 8 + 200 + 8 + 28]
    got = nd.read_data(bytes(only))
    check(got["art"] is None and got["art_why"] == "an art section is missing" and
          got["menu_mp"] == list(nd.PAIR_MENU_MP), "sections 1-2 alone: the feature runs without art")

    # a section twice (nathan.h:334-335 for 1 and 2: the feature off; :177 for 3..15: the art off)
    def with_extra(raw):
        return nd.MAGIC + struct.pack("<I", 16) + b[12:] + raw
    whole = {s: b[o - 8:o + n] for s, o, n in table}
    for sid in (1, 2):
        raises(lambda sid=sid: nd.read_data(with_extra(whole[sid])), "section %d twice turns the feature off" % sid,
               "section %d twice" % sid)
    raises(lambda: nd.read_data(nd.MAGIC + struct.pack("<I", 16) + whole[1] + b[12:]),
           "section 1 twice, the copy first, turns the feature off", "section 1 twice")
    twice = []
    for sid in range(3, 16):
        got = nd.read_data(with_extra(whole[sid]))
        if not (got["art"] is None and got["art_why"] == "an art section is there twice" and
                got["menu_mp"] == list(nd.PAIR_MENU_MP)):
            twice.append(sid)
    check(not twice, "every art section 3..15 twice: the art off, the rest runs%s" % (
        "; not so for %s" % twice if twice else ""))
    short3 = struct.pack("<II", 3, 4) + b"\0" * 4
    got = nd.read_data(nd.MAGIC + struct.pack("<I", 17) + short3 + b[12:] + whole[3])
    check(got["art"] is None and got["art_why"] == "an art section is there twice",
          "a refused section 3, then a good one, then one more: the art off (twice)")
    got = nd.read_data(nd.MAGIC + struct.pack("<I", 16) + short3 + b[12:])
    check(got["art"] is None and got["art_why"] == "section 3 is not 60 bytes",
          "a refused section 3 then a good one: the art stays off for the refused one (as nathan.h's art_bad)")
    s7 = table[6]
    bad7 = bytearray(b)
    struct.pack_into("<I", bad7, s7[1] + 4, 29)
    got = nd.read_data(bytes(bad7))
    check(got["art"] is None and got["art_why"] == "section 7 has a bad list", "a pose list id 29: no art")
    s6 = table[5]
    bad6 = bytearray(b)
    struct.pack_into("<I", bad6, s6[1], 3)
    check(nd.read_data(bytes(bad6))["art_why"] == "section 6's count does not fit", "a Salamander count that does "
          "not fit its section: no art")

    # nathan-dss.txt
    pt = nd.pair_text_first(17)
    check(pt == 0x440E0014 == nd.SETTINGS[6][1], "pair_text_first(17) is Dana's 0x440E0000 + 20")
    check(nd.pair_text_first(1, 0) == 0x040E0000, "pair_text_first: bank package x 4, table 14, the index")
    raises(lambda: nd.pair_text_first(64), "a package above 63 is refused (another text bank)", "0..63")
    raises(lambda: nd.pair_text_first(True), "a true/false package is refused", "0..63")
    text = nd.settings_text(pt)
    vals, log = nd.parse_settings(text)
    f32 = nd._f32
    dana = {k: d if whole else f32(d) for k, d, _lo, _hi, whole, *_ in nd.SETTINGS}   # (fractional keys as f32)
    check(vals == dana and not log, "nathan-dss.txt at Dana's values reads back as them, with no log line")
    check(all(re.fullmatch(r"(#.*|\w+ -?\d+(\.\d+)?)", ln) for ln in text.splitlines()) and text.endswith("\n") and
          "\r" not in text and "player_vtable 2204903656" in text and "pair_text_first 1141768212" in text and
          "mastery_bonus 0.2" in text and "card_depth 60000" in text,
          "nathan-dss.txt: comments and plain decimal \"key number\" lines, LF")
    mine = nd.settings_text(nd.pair_text_first(40), player_vtable=0x82000000, character_id=13, whip_item=300,
                            mercury_item=301, venus_item=302, salamander_item=311, martial_art=12, mastery_bonus=0.35,
                            card_render_list=0)
    v, _ = nd.parse_settings(mine)
    check(v["pair_text_first"] == 0xA00E0014 and v["salamander_item"] == 311 and v["mastery_bonus"] == f32(0.35) and
          v["card_render_list"] == 0 and v["net_tag_a"] == 0x4E41, "the loader's own numbers are written as given")
    raises(lambda: nd.settings_text(pt, damage_at_max=2), "a key the proxy does not read is refused", "unknown")
    raises(lambda: nd.settings_text(pt, character_id=17), "character 17 is refused (1..16)", "character_id")
    raises(lambda: nd.settings_text(pt, martial_art=10), "Martial Art 10 is refused (a base art)", "martial_art")
    raises(lambda: nd.settings_text(pt, whip_item=1.5), "a fractional item id is refused", "whole number")
    raises(lambda: nd.settings_text(pt, player_vtable=0x7FFFFFFF), "a vtable below 0x80000000 is refused",
           "player_vtable")
    raises(lambda: nd.settings_text(0xFFFFFF9C), "a pair_text_first whose last pair passes u32 is refused",
           "pair_text_first")
    raises(lambda: nd.settings_text(pt, bonus_at_max=float("nan")), "a NaN setting is refused", "bonus_at_max")
    raises(lambda: nd.settings_text(pt, heart_mp_multiplier=True), "a true/false setting is refused",
           "heart_mp_multiplier")
    raises(lambda: nd.settings_text(pt, mercury_item=0x6D9 + 8), "Mercury inside the Action cards is refused",
           "overlap")
    raises(lambda: nd.settings_text(pt, whip_item=0x6CE + 9), "the whip inside the Attribute cards is refused",
           "overlap")
    raises(lambda: nd.settings_text(pt, whip_item=0x6CD), "the whip on Mercury is refused", "overlap")
    raises(lambda: nd.settings_text(pt, venus_item=0x6D0), "Action cards inside the Attribute cards are refused",
           "overlap")
    raises(lambda: nd.settings_text(pt, salamander_item=0x6D5), "Attribute cards starting inside the Action cards "
           "are refused", "overlap")
    raises(lambda: nd.parse_settings(text.replace("character_id 12", "character_id 0")),
           "a required key out of range turns the feature off", "character_id")
    raises(lambda: nd.parse_settings(text.replace("martial_art 11\n", "")),
           "a missing required key turns the feature off", "martial_art")
    raises(lambda: nd.parse_settings(text.replace("whip_item 196", "whip_item 1741")),
           "overlapping ids in the file turn the feature off", "overlap")
    v, log = nd.parse_settings("\ufeff" + text.replace("mastery_bonus 0.2", "mastery_bonus 11") + "damage_at_max 2\n"
                               "card_depth x\n")
    check(v["mastery_bonus"] == f32(0.2) and len(log) == 3 and "not known" in log[0] and
          "not \"key number\"" in log[1] and
          log[2] == "settings key mastery_bonus is not a number in 0..10: its default is used", "a bad optional key falls back to Dana's value; unknown keys and bad lines "
          "are logged (as glyphs.h)")
    raises(lambda: nd.settings_text(pt, card_render_list=11), "render list 11 is refused (the game has 11: 0..10)",
           "card_render_list")
    v, log = nd.parse_settings(text.replace("card_render_list 6", "card_render_list 11"))
    check(v["card_render_list"] == 6 and
          log == ["settings key card_render_list is not a whole number in 0..10: its default is used"],
          "card_render_list 11 in the file: Dana's 6 is used (nathan.h opt 0..10)")

    # 6-decimal text: a number it does not hold exactly is refused, not rounded; the range is the proxy's reading
    raises(lambda: nd.settings_text(pt, mastery_bonus=1e-7), "mastery_bonus 1e-7 (written \"0\") is refused",
           "6 decimals")
    raises(lambda: nd.settings_text(pt, card_depth=1.0000004), "card_depth 1.0000004 (written \"1\") is refused",
           "6 decimals")
    raises(lambda: nd.settings_text(pt, mastery_bonus=0.1 + 0.2), "0.1 + 0.2 (not 0.3 exactly) is refused",
           "6 decimals")
    held = nd.settings_text(pt, mastery_bonus=0.000001, card_depth=999999.5, bonus_at_max=9.999999)
    check("mastery_bonus 0.000001\n" in held and "card_depth 999999.5\n" in held and
          "bonus_at_max 9.999999\n" in held, "numbers the 6 decimals hold are written as given")
    real_pn = nd._parse_number
    try:   # (the range is checked on what parse_number() makes of the text, not on Python's float())
        nd._parse_number = lambda t: (11.0, "") if t == "9.5" else real_pn(t)
        raises(lambda: nd.settings_text(pt, bonus_at_max=9.5), "the range is checked on parse_number()'s reading",
               "as the proxy reads it")
    finally:
        nd._parse_number = real_pn
    # values as the proxy keeps them: fractional keys as f32, whole-number keys as read
    v, _ = nd.parse_settings(text.replace("bonus_at_max 2\n", "bonus_at_max 1.1\n")
                             .replace("card_depth 60000\n", "card_depth 123456.789\n"))
    check(v["bonus_at_max"] == f32(1.1) != 1.1 and v["card_depth"] == f32(123456.789) and
          v["heart_mp_multiplier"] == 2.0 and v["player_vtable"] == 0x836C28E8 and v["character_id"] == 12 and
          all(type(v[k]) is float for k, _d, _lo, _hi, whole, *_ in nd.SETTINGS if not whole),
          "parse_settings: fractional keys rounded to f32 (nathan.h's float), whole keys unchanged")
    # a str that has no UTF-8 is the module's error
    raises(lambda: nd.parse_settings(text + "# \ud800\n"), "a lone surrogate in a str is refused", "not valid text")

    # tokenizing as glyphs.h read_settings(): fgets(line, 512), sscanf "%63s %n" (C whitespace only), parse_number
    rest = text.replace("mastery_bonus 0.2\n", "").encode("ascii")

    def mastery(line):
        got, lg = nd.parse_settings(rest + line)
        return got["mastery_bonus"], lg
    for line, want, what in (
            (b"mastery_bonus\x0b0.5\n", 0.5, "a vertical tab between key and number (C whitespace)"),
            (b"mastery_bonus\x0c0.5\n", 0.5, "a form feed between key and number"),
            (b"\x0cmastery_bonus 0.5\n", 0.5, "a form feed before the key (sscanf %s skips it)"),
            (b"mastery_bonus 0.5\r\n", 0.5, "CR LF"),
            (b"mastery_bonus 0.5", 0.5, "no LF at the end of the file"),
            (b"mastery_bonus 0.5\0junk\n", 0.5, "a NUL ends the line (C string)"),
            (b"mastery_bonus\x1c0.5\n", 0.2, "\\x1c is not C whitespace (Python's split() would split there)"),
            (b"mastery_bonus\x850.5\n", 0.2, "\\x85 is not C whitespace"),
            (b"mastery_bonus\xa00.5\n", 0.2, "\\xa0 is not C whitespace"),
            (b"mastery_bonus 0.5\x0b\n", 0.2, "a vertical tab after the number (only space, tab, CR, LF may follow)"),
            (b"mastery_bonus 0.5 x\n", 0.2, "text after the number"),
            (b"#" + b"x" * 510 + b"mastery_bonus 0.5\n", 0.5,
             "a 528-byte comment line: fgets reads its last 17 bytes as a line of their own"),
            (b"#" + b"x" * 509 + b"mastery_bonus 0.5\n", 0.2, "a 527-byte comment line: its second piece is "
             "\"astery_bonus 0.5\""),
            (b"mastery_bonus 0.5" + b" " * 600 + b"\n", 0.5, "a 618-byte line of trailing spaces: two pieces, both fine"),
            (b"mastery_bonus 0.5" + b" " * 494 + b"9\n", 0.5, "a number cut by the 511-byte piece: the first piece "
             "counts, \"9\" is a bad line"),
            (b"x" * 500 + b"\nmastery_bonus 0.5\n", 0.5, "a 501-byte line, then the key")):
        got, lg = mastery(line)
        check(got == f32(want), "settings: %s -> mastery_bonus %s (%s)" % (what, got, "; ".join(lg) or "no log"))
    got, lg = mastery(b"m" * 63 + b"1\n")
    check(got == f32(0.2) and lg == ["settings key %s is not known here (ignored)" % ("m" * 63)],
          "a 64-character key: %63s takes 63, the 64th is read as the number (as sscanf)")
    got, lg = mastery(b"\xef\xbb\xbfmastery_bonus 0.5\n")
    check(got == f32(0.2) and len(lg) == 1 and "not known" in lg[0], "a BOM after the first line is not skipped")
    v, lg = nd.parse_settings(b"\xef\xbb\xbf" + text.encode("ascii"))
    check(v == dana and not lg, "a UTF-8 BOM at the start of the file (bytes) is skipped")
    h = open(os.path.join(TOOLS, "hodproxy", "gamecore.h"), encoding="utf-8").read()   # (the settings reader, A1; glyphs.h retired)
    check("char line[512];" in h and "fgets(line, sizeof line, f)" in h and 'sscanf(p, "%63s %n", key, &n) == 1' in h
          and "while (*p == ' ' || *p == '\\t') p++;" in h and
          "(*q == ' ' || *q == '\\t' || *q == '\\r' || *q == '\\n')" in h and nd.LINE_BYTES == 512,
          "gamecore.h read_settings() reads as mirrored (line[512], fgets, %63s %n, space/tab skip, the tail rule)")


# =========================================================================== Dana's balance numbers, from his files

def dana_balance():
    cards = os.path.join(DANA_NATHAN, "tools", "nathan_cards.py")
    balance_py = os.path.join(DANA_NATHAN, "tools", "nathan_dss_balance.py")
    balance_json = os.path.join(DANA_NATHAN, "config", "nathan_dss_balance.json")
    if not all(os.path.isfile(f) for f in (cards, balance_py, balance_json)):
        print("skip: Dana's repo is not here (%s)" % DANA_NATHAN)
        return
    src = open(cards, encoding="utf-8").read()
    bsrc = open(balance_py, encoding="utf-8").read()
    cfg = json.load(open(balance_json, encoding="utf-8"))
    # the rules, as his files have them (a change there fails here rather than going unseen)
    rules = ["def cost(value):return max(1,math.ceil(value*CONFIG['scale'])) if value>0 else 0",
             "amount=value*CONFIG['scale'] if unit=='sec' else cost(value)",
             "return f'{amount:g} MP/{unit}'",
             r"text=re.sub(r'(\d+(?:\.\d+)?) MP/(sec|swing|attack|use|cast|bomb|shot)',replace,text)",
             "variable='k'+name+('Cost' if name in ('Uranus','Crash') else 'Mp')",
             "rows.append(f'constexpr float {variable}[{len(values)}]={{'+','.join(str(cost(v)) for v in values)+'};')"]
    card_rules = [r"_MP=re.compile(r'(?:; |\n)(\d+(?:\.\d+)?) MP/\w+\.')",
                  "PAIR_MENU_MP.append(max(1,math.floor(float(_found[0])+.5)) if _found else 0)",
                  "PAIR_DESCRIPTIONS=[balance_description(text) for text in PAIR_DESCRIPTIONS]",
                  "ACTIONS=('Mercury','Venus','Jupiter','Mars','Diana','Apollo','Neptune','Saturn','Uranus','Pluto')",
                  "elif i==0 and action in ('Jupiter','Mars','Diana','Apollo','Neptune','Saturn','Pluto'):",
                  "elif action=='Jupiter' and i==6:", "elif action=='Pluto' and i in (2,4,7):",
                  "elif action=='Uranus':", "effect+=f'\\n{COSTS[i]} MP/swing.'"]
    missing = [r for r in rules if r not in bsrc] + [r for r in card_rules if r not in src]
    check(not missing, "Dana's cost and menu MP rules are as transcribed here%s" % (
        "; not found: %s" % missing if missing else ""))
    scale = cfg["scale"]

    def cost(v):
        return max(1, math.ceil(v * scale)) if v > 0 else 0

    def description(text):   # nathan_dss_balance.py:8-14
        def replace(m):
            value, unit = float(m[1]), m[2]
            amount = value * scale if unit == "sec" else cost(value)
            return f"{amount:g} MP/{unit}"
        text = re.sub(r"(\d+(?:\.\d+)?) MP/(sec|swing|attack|use|cast|bomb|shot)", replace, text)
        return re.sub(r"(\d+) MP per swing", lambda m: f"{cost(int(m[1]))} MP per swing", text)

    def literal(pattern):
        m = re.search(pattern, src, re.M)
        if not m:
            raise ValueError("not in nathan_cards.py: %s" % pattern)
        return m

    def unescape(s):
        return s.replace("\\n", "\n")
    costs = ast.literal_eval(literal(r"^COSTS=(\([\d,]+\))$").group(1))
    venus = tuple(unescape(x) for x in ast.literal_eval(literal(r"^venus=(\(.*\))$").group(1)))
    block = src[src.index("elif i==0 and action in"):src.index("}[action]")]
    first = {a: unescape(t) for a, t in re.findall(r"'(\w+)':'([^']*)'", block)}
    jupiter6 = unescape(literal(r"elif action=='Jupiter' and i==6:\s*effect='([^']*)'").group(1))
    pm = literal(r"effect=\{2:'([^']*)',4:'([^']*)',7:'([^']*)'\}\[i\]")
    pluto = {2: unescape(pm.group(1)), 4: unescape(pm.group(2)), 7: unescape(pm.group(3))}
    uranus = ast.literal_eval(literal(r"^\s+effect\+=f'\\n\{(\([\d,]+\))\[i\]\} MP/cast\.'$").group(1))
    suffix = {a: (ast.literal_eval("(%s)" % t), u) for a, t, u in re.findall(
        r"action=='(\w+)'(?: and i!=5)?:effect\+=f'\\n\{\(([\d,]+)\)\[i\]\} MP/(\w+)\.'", src)}
    neptune = literal(r"elif action=='Neptune':effect\+='(\\n3 MP/sec\.)'").group(1)
    check(set(first) == {"Jupiter", "Mars", "Diana", "Apollo", "Neptune", "Saturn", "Pluto"} and
          set(suffix) == {"Mars", "Diana", "Apollo", "Saturn", "Jupiter", "Pluto"} and len(costs) == 10 and
          len(venus) == 10 and len(uranus) == 10 and "elif action=='Pluto' and i!=5:effect+=" in src,
          "Dana's pair texts read from nathan_cards.py (Mercury, Venus, the Salamander pairs, Jupiter + Griffin, Pluto "
          "specials, Uranus, six per-action cost tuples, Neptune)")
    actions = ("Mercury", "Venus", "Jupiter", "Mars", "Diana", "Apollo", "Neptune", "Saturn", "Uranus", "Pluto")
    menu = []
    for action in actions:   # nathan_cards.py:166-207 (the texts without an MP part left as "x.")
        for i in range(10):
            if action == "Mercury":
                effect = "x Whip; STR 1%%.\n%d MP/swing." % costs[i]
            elif action == "Venus":
                effect = venus[i]
            elif i == 0 and action in first:
                effect = first[action]
            elif action == "Jupiter" and i == 6:
                effect = jupiter6
            elif action == "Pluto" and i in (2, 4, 7):
                effect = pluto[i]
            elif action == "Uranus":
                effect = "x.\n%d MP/cast." % uranus[i]
            else:
                effect = "x."
                if action in suffix and not (action == "Pluto" and i == 5):
                    effect += "\n%d MP/%s." % (suffix[action][0][i], suffix[action][1])
                elif action == "Neptune":
                    effect += unescape(neptune)
            found = re.findall(r"(?:; |\n)(\d+(?:\.\d+)?) MP/\w+\.", description("%s + y\n%s" % (action, effect)))
            menu.append(max(1, math.floor(float(found[0]) + .5)) if found else 0)
    check(tuple(menu) == nd.PAIR_MENU_MP, "PAIR_MENU_MP is Dana's kPairMenuMp, derived from his nathan_cards.py and "
          "balance (%s)" % ("same" if tuple(menu) == nd.PAIR_MENU_MP else "his: %s" % menu))
    crash = tuple(float(cost(v)) for v in cfg["cotm_costs"]["Crash"])
    check(crash == nd.CRASH_COST, "CRASH_COST is Dana's kCrashCost, cost() of config/nathan_dss_balance.json "
          "cotm_costs.Crash (%s)" % (crash,))
    pair = cfg["pair_level"]
    dana = {k: d for k, d, *_ in nd.SETTINGS}
    check(pair["bonus_at_max"] == dana["bonus_at_max"] and pair["healing_at_max"] == dana["healing_at_max"] and
          cfg["tackle"] is not None and "kTackleArt=11" in bsrc,
          "the settings' Dana values from his balance config (bonus_at_max, healing_at_max) and kTackleArt")
    srcdir = os.path.join(DANA_NATHAN, "src")
    text = "".join(open(os.path.join(srcdir, f), encoding="utf-8").read() for f in sorted(os.listdir(srcdir)))
    needles = ["constexpr uint32_t kVtable = 0x836C28E8;",
               "constexpr uint32_t kMercury = 0x6CD, kVenus = 0x6D9, kSalamander = 0x6CE, kWhip = 0xC4;",
               "const auto equipment=save+0x28+11*15*4;", "ctx.r3.u64=0x440E0000u+20+selected*10+item-kSalamander;",
               "constexpr uint32_t kNetTagA=0x4E41,kNetTagB=0x5448;", "const auto bonus=scaled/5;",
               "s.attribute==5) ctx.f1.f64*=2;", "Read(base,weapon+0x88)!=0x91", "constexpr float kCardDepth=60000;",
               "constexpr uint32_t kCardList=6;"]
    gone = [n for n in needles if n not in text]
    check(not gone, "every other settings default is in Dana's src as cited%s" % ("; not found: %s" % gone if gone
                                                                                else ""))


# =========================================================================== the real DSS art build

def real_rom():
    try:
        import test_cotm_dss_art as tda
    except Exception as e:  # noqa: BLE001
        print("skip: test_cotm_dss_art could not be loaded (%s)" % e)
        return
    from hodlib import cotm_dss_art as da, cotm_nathan as cn, cotm_trace as ct, sotn_sprites as ss
    from pathlib import Path
    tcn = tda.tcn
    rom = tcn.load_rom()
    if rom is None:
        print("skip: the Circle of the Moon (USA) zip is not here (%s)" % tcn.COTM_ZIP)
        return
    simon = os.path.join(tcn.SIMON_DATA, "opd", "player", "simon")
    need = [os.path.join(simon, n) for n in cn.SIMON_FILES] + \
        [os.path.join(tcn.SIMON_DATA, "opd", "weapon", "wp", n) for n in
         ("p_wpaa.opd", "p_wpab.opd", "p_wpac.opd", "c_wpaa.col", "f_wpaa.csr")] + \
        [os.path.join(tda.GAME_DATA, "opd", "skill", "uy", "p_uy0%d.opd" % k) for k in range(3)] + \
        [os.path.join(tcn.DIVE_KICK, n) for n in cn.DIVE_KICK_FILES]
    missing = [q for q in need if not os.path.isfile(q)]
    if missing:
        print("skip: inputs missing (%s)" % missing[0])
        return
    if tda.Image is None:
        print("skip: Pillow is not installed (the DSS art build needs it)")
        return
    read, game_read = ss.folder_reader(tcn.SIMON_DATA), ss.folder_reader(tda.GAME_DATA)
    dive = {n: Path(tcn.DIVE_KICK, n).read_bytes() for n in cn.DIVE_KICK_FILES}
    t0 = time.perf_counter()
    lib = cn.Library(rom)
    body, _ = cn.body_sprite(lib, read, dive)
    _files, rep = da.build(lib, read, game_read, dive, traces=ct.all_traces(rom), body=body)
    p = rep["proxy"]
    t1 = time.perf_counter()
    b = nd.data_bytes(p)
    t2 = time.perf_counter()
    print("     DSS art build %.1f s; nathan-dss.dat %d bytes in %.2f s, sha256 %s" % (
        t1 - t0, len(b), t2 - t1, hashlib.sha256(b).hexdigest()))
    table, end = walk(b)
    sizes = section_sizes(p)
    check([s for s, _o, _n in table] == list(range(1, 16)) and end == len(b) and
          all(n == sizes[s] for s, _o, n in table),
          "the real file: sections 1..15, each its length (%s)" % {s: n for s, _o, n in table})
    got = nd.read_data(b)
    bad = same_as_proxy(got, p)
    check(not bad and got["menu_mp"] == list(nd.PAIR_MENU_MP) and got["crash_cost"] == list(nd.CRASH_COST),
          "every value of the real file is report[\"proxy\"]'s (%d frames, %d body effect layers, %d kAllPoses, %d "
          "kAllFx rows)%s" % (p["kAllDssEnd"], sum(x != nd.NONE for x in p["kBodyEffects"]), len(p["kAllPoses"]),
                              len(p["kAllFx"]), "; differ: %s" % bad if bad else ""))
    try:
        h = tda.parse_headers(rep["headers"])
    except (ValueError, KeyError, IndexError, TypeError) as e:
        check(False, "the build's headers read back (%s)" % e)
        return
    a = got["art"]
    check(a["c"] == [h[n] for n in nd.CONSTANTS] and a["effects"] == h["kBodyEffects"] and
          [list(x) for x in a["lists"][28]] == h["kBlackDogAura"] and
          [list(x) for x in a["cores"]] == [c for row in h["kSummonCores"] for c in row] and
          a["fx"] == h["kAllFx"] and a["salamander"] == sorted(h["SalamanderBody"]),
          "the real file's numbers are also the build's Dana-format headers' (constants, kBodyEffects, "
          "kBlackDogAura, kSummonCores, kAllFx, SalamanderBody)")


def main():
    synthetic()
    dana_balance()
    real_rom()
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
