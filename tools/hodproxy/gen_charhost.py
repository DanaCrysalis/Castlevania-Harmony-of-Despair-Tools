"""Writes tools/hodproxy/charhost_templates.h: the character host templates (tools/charhost/templates/*.json, H2) as the
proxy's tables (charhost.h, spec v0.23, CHARACTER_HOST_DESIGN.md H5).

The JSON is the source; this script adds only what H5 needs that H2 did not record, each fingerprinted here against
the template's own module image (the engine checks the same fingerprints in each seat's clone at the host player's
first update, so a wrong rva fails closed, never runs):
  - ctor:    the state-object constructor (r3 the object, r4 ctrl: +0 the base state vtable, +4 ctrl, +8 ctrl+88,
             +12 ctrl entry 271, +16 0.0), the call init makes for every state (SIMON_TEMPLATE_RE §2.1);
  - tryhurt: TryHurt (r3 a state object -> r3 low byte: it changed the state), the first call of every state update
             (R7, spec question Q1);
  - nofloor: the no-floor check (the same shape: setState 15), every state update's second call (Q1);
  - startmotion (optional): an attack state's own start-motion function, its state vtable's entry 5 (r3 the state
             object, r4 the motion, r5 -> obj+28: ctrl+584 = r4, ctrl+7 = ctrl+8 = 1, the motion timers reset), which
             `held` rules call to start their motion (Simon 0x1BEF8, states 23-25; Soma's states have none: a bare
             write);
  - free_motions: the motion ids named motions take (spec v0.23 D, Q7), in order: ids whose stock entry has no
             animation (word 0 = 0xFF, checked here) and that neither the module nor the exe sets (read in the module's
             motion writes, ctrl+584; the exe's per-motion overrides stop at 0x49). Read from the template's motions
             table "free" (template.free_motions, as the Mod Loader does): Simon 193-235, Soma 45 ids (SOMA_TEMPLATE_RE
             §4.5).
The motion entry (8 bytes, the table at the template's `motions` rva, each player's copy at entity+0x74): word 0 the
animation index in the character's .opd animation list (0xFF: keep the current one; the exe reads it in 8244A250 and
gives it to 823D4098), word 1 flags (0 or 2; no reader found in the exe or the module: kept).
usage: python -I tools/hodproxy/gen_charhost.py [--check]   (--check: exit 1 when the header is out of date)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from charhost import template as T   # noqa: E402

OUT = os.path.join(HERE, "charhost_templates.h")
TEMPLATES = ("simon", "soma", "maria", "charlotte", "shanoa")

# (name -> {fact: (rva, words)}): read in each module's recompiled code (generated/dllsimon, dllsoma) and the RE docs
EXTRA = {
    "simon": {"ctor": (0x1C6F8, 26), "tryhurt": (0x1C760, 84), "nofloor": (0x1C8B0, 30), "startmotion": (0x1BEF8, 29)},
    "soma": {"ctor": (0x1B020, 26), "tryhurt": (0x1B088, 84), "nofloor": (0x1B1D8, 30)},
    "maria": {"ctor": (0x1A230, 26), "tryhurt": (0x1A298, 84), "nofloor": (0x1A3E8, 30)},
    "charlotte": {"ctor": (0x1A978, 26), "tryhurt": (0x1A9E0, 84), "nofloor": (0x1AB30, 30), "startmotion": (0x1A120, 31)},
    # (slotaccept: her slot donor, state 38, has the shared accept-attack answer 1 (li r3,1); the copy points its accept
    #  word at the shared answer 0 (SHANOA_TEMPLATE_RE.md 4.4), as the other templates' donors answer)
    "shanoa": {"ctor": (0x1A6E0, 26), "tryhurt": (0x1A748, 84), "nofloor": (0x1A898, 30), "startmotion": (0x19E88, 31),
               "slotaccept": (0x1CC48, 2)},
}
MAX_FREE = 64
# Every template's base class keeps these at the same ctrl offsets (both base updates are the same code: Soma RE §4.1)
DT_AT = 564      # ctrl+564: the frame's seconds, the base update's own dt (no state update gets an f1)
STATES_AT = 92   # ctrl+92: the 54 state-object pointers
OBJECTS = {"entity": 0, "ctrl": 1, "body": 2, "jump_state": 3}
TYPES = {"i32": 0, "u32": 1, "u8": 2, "f32": 3}
ACCESS = {"read": 0, "owner_write": 1}


def num(v):
    return T.num(v)


def u32(image, rva):
    return struct.unpack_from(">I", image, rva)[0]


def c_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def one(name):
    t = T.load(name)
    errs = T.validate(t)
    if errs:
        raise SystemExit("%s: %s" % (name, errs[0]))
    path = T.default_module(t)
    if not path:
        raise SystemExit("%s: the template's module is not in the checkout (%s)" % (name, t["module"]["path"]))
    with open(path, "rb") as f:
        image = T.unpack(f.read())
    sigs = {k: (rva, w, T.code_sig(image, rva, w)) for k, (rva, w) in EXTRA[name].items()}
    m, st = t["module"], t["states"]
    objs = t["objects"]
    for o, want in (("ctrl", 0x924), ("body", 0x58), ("jump_state", 0x88)):
        if num(objs[o]["at"]) != want:
            raise SystemExit("%s: object %s at %s, the engine's %#x" % (name, o, objs[o]["at"], want))
    hooks = {h["name"]: h for h in t["hooks"]}
    ss, cmd = hooks["script_states"], hooks["martial_query"]
    mo, vc = hooks["motions"], hooks["voice_cue"]
    if mo["entry_size"] != 8 or num(mo["player_copy"]) != 0x74:
        raise SystemExit("%s: the motion table is not 8-byte entries copied to entity+0x74" % name)
    free = T.free_motions(t)   # (the template's motions table "free": the one list the Mod Loader reads too)
    if any(not isinstance(i, int) for i in free) or len(free) > MAX_FREE or len(set(free)) != len(free):
        raise SystemExit("%s: free_motions: more than %d, or repeated" % (name, MAX_FREE))
    for i in free:
        if not 0 <= i < mo["count"] or u32(image, num(mo["rva"]) + 8 * i) != 0xFF:
            raise SystemExit("%s: free motion %d has an animation in the module's table" % (name, i))
    silent = vc["answers"]["silent"]
    if T.code_sig(image, num(silent["rva"]), silent["words"]) != num(silent["sig"]):
        raise SystemExit("%s: voice_cue's silent answer differs from its fingerprint" % name)
    if num(vc["vtable_rva"]) != num(m["vtable_rva"]) or             u32(image, num(m["vtable_rva"]) + 4 * vc["entry"]) != num(m["image_base"]) + num(vc["stock_rva"]):
        raise SystemExit("%s: voice_cue's vtable word is not its stock function" % name)
    so = st["slot_object"]
    if not set(so["states"]) <= set(st["slots"]) or len(st["slots"]) > 16:
        raise SystemExit("%s: the slot objects' states are not among its (at most 16) slots" % name)
    fields = []
    for fname, f in t["fields"].items():
        if "object" not in f:
            continue
        lo, hi = f.get("range", [0, 0])
        fields.append("    {%s, %d, %d, %d, %d, %r, %r, %r}" % (
            c_str(fname), OBJECTS[f["object"]], num(f["offset"]), TYPES[f["type"]], ACCESS[f["access"]], float(lo),
            float(hi), float(f.get("default", 0))))
    offs = []
    for g in t["native_off"]:
        kind, mask, at, frm, to = 0, 0, 0, 0, 0
        stops = g.get("also_stops", [])
        if "suppress_pressed" in g:
            kind, mask = 1, num(g["suppress_pressed"])
        elif "redirect_state" in g:
            kind, frm, to = 2, g["redirect_state"]["from"], g["redirect_state"]["to"]
        elif "clear_bits" in g:
            cb = g["clear_bits"]
            if cb["object"] != "ctrl" or cb["type"] != "u32":
                raise SystemExit("%s: native_off %s: clear_bits on %s %s" % (name, g["group"], cb["object"], cb["type"]))
            kind, mask, at = 3, num(cb["bits"]), num(cb["offset"])
        else:
            raise SystemExit("%s: native_off %s: an unknown kind" % (name, g["group"]))
        if len(stops) > 1:
            raise SystemExit("%s: native_off %s: more than one also_stops" % (name, g["group"]))
        offs.append("    {%s, %d, 0x%X, %d, %d, %d, %d, %d}" % (c_str(g["group"]), kind, mask, at, frm, to,
                                                              stops[0] if stops else 0, 1 if g.get("required") else 0))
    der = {k: f["derived"] for k, f in t["fields"].items() if "derived" in f and "in" in f["derived"]}
    g_in, c_in = der["grounded"]["in"], der["crouching"]["in"]
    if der["grounded"]["field"] != "air_mode" or der["crouching"]["field"] != "state" or len(g_in) > 4 or len(c_in) > 4:
        raise SystemExit("%s: grounded/crouching are not the shapes the engine reads" % name)
    mv = t["move"]
    for k in ("walk_speed", "jump_velocity", "gravity_scale"):
        if mv[k]["kind"] != "scale":
            raise SystemExit("%s: move.%s is not a scale" % (name, k))
    aj = mv["air_jumps_max"]
    slots = st["slots"]
    rows = [
        "  {%s, %s, 0x%X, %d," % (c_str(name), c_str(t["base"]), num(m["vtable_rva"]), m["vtable_entries"]),
        "   %d, {%s}," % (len(slots), ", ".join(str(s) for s in slots)),
        "   %d, {%s}, // slots made by the engine (no native object)" % (
            len(so["states"]), ", ".join(str(s) for s in so["states"])),
        "   0x%X, %d, 0x%X, // the slot vtable (words 3-4 copied), the slot object's size, the allocator word" % (
            num(ss["vtable_rva"]), so["size"], num(so["alloc_word_rva"])),
    ]
    for k in ("ctor", "tryhurt", "nofloor"):
        rva, w, sig = sigs[k]
        rows.append("   {0x%X, %d, 0x%016XULL}, // %s" % (rva, w, sig, k))
    f = cmd["function"]
    rows.append("   %d, {0x%X, %d, 0x%016XULL}, // martial_query: ctrl vtable entry, its stock function" % (
        cmd["entry"], num(f["rva"]), f["words"], num(f["sig"])))
    rows.append("   %d, %d, %d, %d, {%s}, %d, {%s}, // states: count, idle, fall, death, landing, hurt" % (
        st["count"], st["idle"], st["fall"], st["death"], ", ".join(str(s) for s in st["landing"][:2]),
        len(st["hurt"][:6]), ", ".join(str(s) for s in st["hurt"][:6])))
    rows.append("   %d, {%s}, %d, {%s}, // grounded (air_mode in), crouching (state in)" % (
        len(g_in), ", ".join(str(x) for x in g_in), len(c_in), ", ".join(str(x) for x in c_in)))
    rows.append("   %r, %r, %d, %d, %d, {%s}, {%s}, // move scales; air jumps: native, max, the air-jump state, "
                "take-offs, resets" % (
                    float(mv["walk_speed"]["range"][0]), float(mv["walk_speed"]["range"][1]), aj["native"],
                    aj["range"][1], aj["air_jump_state"], ", ".join(str(s) for s in aj["take_off_states"][:2]),
                    ", ".join(str(s) for s in aj["reset_states"][:2])))
    rows.append("   %d, kFields_%s, %d, kOff_%s," % (len(fields), name, len(offs), name))
    rows.append("   %d, %d, %s, // motions: count, free ids (named motions take them in order)" % (
        mo["count"], len(free), "kFreeMotions_%s" % name if free else "nullptr"))
    rows.append("   %d, 0x%X, {0x%X, %d, 0x%016XULL}, // voice_cue: ctrl vtable entry, stock rva, the silent answer" % (
        vc["entry"], num(vc["stock_rva"]), num(silent["rva"]), silent["words"], num(silent["sig"])))
    sm = sigs.get("startmotion")
    rows.append("   {0x%X, %d, 0x%016XULL}, // startmotion: an attack state's vt[5] (0: none)" % (sm if sm else (0, 0, 0)))
    sa = sigs.get("slotaccept")
    if sa and [struct.unpack_from(">I", image, sa[0] + 4 * k)[0] for k in range(2)] != [0x38600000, 0x4E800020]:
        raise SystemExit("%s: slotaccept 0x%X is not `li r3,0; blr`" % (name, sa[0]))
    rows.append("   {0x%X, %d, 0x%016XULL}}, // slot_accept: the slot copy's accept answer (0: the donor's own)" % (
        sa if sa else (0, 0, 0)))
    return name, fields, offs, rows, free


def render():
    out = ["// charhost_templates.h: generated by tools/hodproxy/gen_charhost.py from tools/charhost/templates/*.json and the",
           "// fingerprints it reads in each template's module (DO NOT EDIT; re-run the script after a template changes).",
           "#pragma once", "#include <cstdint>", "", "namespace charhost {", "",
           "static const uint32_t kDtAt = %d, kStatesAt = %d;   // (ctrl offsets every template's base class shares)" % (
               DT_AT, STATES_AT), ""]
    tmpl_rows = []
    for name in TEMPLATES:
        n, fields, offs, rows, free = one(name)
        if free:
            out.append("static const uint16_t kFreeMotions_%s[] = {%s};" % (n, ", ".join(str(i) for i in free)))
        out.append("static const Field kFields_%s[] = {" % n)
        out += [x + "," for x in fields]
        out.append("};")
        out.append("static const NativeOffGroup kOff_%s[] = {" % n)
        out += [x + "," for x in offs]
        out.append("};")
        tmpl_rows += rows
    out.append("static const Template kTemplates[] = {")
    out += tmpl_rows
    out.append("};")
    out.append("static const int kNumTemplates = %d;" % len(TEMPLATES))
    out += ["", "}  // namespace charhost", ""]
    return "\n".join(out)


def main(argv):
    text = render()
    if "--check" in argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else ""
        if cur != text:
            print("charhost_templates.h is out of date: run python -I tools/hodproxy/gen_charhost.py")
            return 1
        print("charhost_templates.h is up to date")
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote %s (%d templates)" % (OUT, len(TEMPLATES)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
