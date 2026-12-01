"""The mods that come with the tools, by identity (Dana's request 1, 2026-12-02): which .hodmod files the tools ship, so
the Mod Loader can tell the shipped file from a newer version a player added (an update of a built-in mod) or a file
copied over the shipped one by hand.

tools/modloader/mods/shipped.json (RECORD, written by tools/make_hodmods.py with every built-in it builds):

  {"format": 1, "mods": {"<mod id>": {"uuid": "<mod uuid>", "version": 7, "privileged": ["needs:code-patch", ...]}}}

"privileged" lists what the shipped version does that only the mods that come with the tools may do (privileged()): the
loader functions that change the game's program code, a player character with game file changes next to its package,
its own player module, pins and built-in character UUIDs, character entries without a host, enemy kit recipes other
than module-clone, shot modules outside those rules, and package files made as native code (nathan-module and the
like). An update keeps the built-in's identity, so it keeps the built-in's rules, but never more than the shipped
version does: no compiled mod code comes back through an update (the user's rule, 2026-12-01).

An update (update_problem) has the shipped uuid and id and a higher version, and nothing privileged the shipped version
doesn't have. A file in the tools' mods folder is the shipped one when it has the shipped uuid and id and the shipped
version; with a higher version it is an update copied in by hand (the same rules); anything else there is refused. With
no record (an older tools folder, the suites' own folders) every file there is the tools' own, as before."""
import json
import os

from . import aotcache, charseats, cotmkit, hodmod, playerhost

RECORD = "shipped.json"
FORMAT = 1
CODE = {"code-patch", "stage-time", "survival-arena"} | (set(hodmod.FEATURES) - {"behaviour"})   # (the loader functions
# only the tools' own mods may use: hodmods.Mods.CODE)
NATIVE_MAKES = ("nathan-module", "cotm-enemy-modules")   # (package / kit kinds that build compiled mod code)


def privileged(m):
    """What a parsed manifest (hodmod.Patch.m) does that only the mods that come with the tools may do -> sorted list
    of strings (the module doc). Every `not builtin` rule of hodmods.Mods.scan / char_seats and cotmkit.spec_of has an
    entry here, so an update can't use one its shipped version doesn't."""
    out = {"needs:" + n for n in set(m.get("needs") or []) & CODE}
    if m.get("character"):
        out.add("character")
    if cotmkit.added_shots_problem(m):
        out.add("shots")
    kit = m.get("enemy_kit")
    if kit:   # (any kit: the tools' own mods' kits skip the added-kit checks, cotmkit.spec_of / kit_claim_problem: the
        out.add("enemy-kit")   # CotM modules' names and reserved slots, the official templates)
        out |= {"kit-recipe:" + r["kind"] for r in kit.get("recipes") or [] if r.get("kind") != "module-clone"}
    elif m.get("id") == cotmkit.MOD_ID:   # (cotmkit.spec_of: the built-in CotM kit from its constants, native)
        out.add("kit:constants")
    for sp in m.get("packages") or []:
        pm = sp.get(playerhost.KEY)
        if pm is not None:
            out.add("player-module:%s" % (pm.get("code") or "") if isinstance(pm, dict) else "player-module")
        for rel, r in (sp.get("make") or {}).items():
            if r.get("kind") in NATIVE_MAKES or rel.lower().endswith(aotcache.NATIVE_EXTS) and \
                    r.get("kind") != "module-clone":   # (module-clone shots: any mod's, cotmkit.added_shots_problem)
                out.add("native-make:" + str(r.get("kind")))
    hosted = {h["uuid"] for h in hodmod.host_characters(m)}
    for c in m.get("characters") or []:
        if c.get("pin") is not None:
            out.add("pin:%s:%s" % (c["uuid"], c["pin"]))
        if c["uuid"] in charseats.PINS:
            out.add("builtin-character:" + c["uuid"])
        if c["uuid"] not in hosted:
            out.add("bare-character:" + c["uuid"])
    return sorted(out)


def entry(m):
    """A parsed manifest's record entry."""
    return {"uuid": m["uuid"], "version": m["version"], "privileged": privileged(m)}


def load(folder):
    """The record in a tools mods folder -> {mod id: entry}, or None when there is none (every file there is the tools'
    own: the module doc). A record that can't be read counts as none (it is the tools' own file, as the code is)."""
    try:
        with open(os.path.join(folder, RECORD), encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        return None
    mods = r.get("mods") if isinstance(r, dict) else None
    if not isinstance(mods, dict):
        return None
    return {k: v for k, v in mods.items() if isinstance(k, str) and isinstance(v, dict) and isinstance(v.get("uuid"), str)
            and isinstance(v.get("version"), int) and isinstance(v.get("privileged"), list)}


def note(folder, m):
    """Record a built mod as shipped (make_hodmods.py, after writing its file)."""
    path = os.path.join(folder, RECORD)
    try:
        with open(path, encoding="utf-8") as f:
            r = json.load(f)
        if not isinstance(r, dict) or not isinstance(r.get("mods"), dict):
            raise ValueError
    except (OSError, ValueError):
        r = {"format": FORMAT, "mods": {}}
    r["mods"][m["id"]] = entry(m)
    r["mods"] = dict(sorted(r["mods"].items()))
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(r, f, indent=1)
        f.write("\n")
    os.replace(path + ".tmp", path)


def update_problem(m, shipped, title="", higher=True):
    """Why a parsed manifest is not an update of the shipped mod with its id (shipped: that mod's record entry), or None.
    higher: its version must be higher than the shipped one (else: equal or higher, a file in the tools' own folder)."""
    title = title or m.get("title") or m["id"]
    if m["uuid"] != shipped["uuid"]:
        return ("%s has the id of a mod that comes with the tools (%s) and another uuid: it is a different mod, and two "
                "mods can't share an id" % (title, m["id"]))
    if m["version"] < shipped["version"] or (higher and m["version"] == shipped["version"]):
        return ("%s comes with the tools already (version %d; this one is version %d): an update of a mod that comes "
                "with the tools must have a higher version" % (title, shipped["version"], m["version"]))
    extra = sorted(set(privileged(m)) - set(shipped["privileged"]))
    if extra:
        return ("%s is an update of a mod that comes with the tools, but it does what the version these tools ship "
                "doesn't, which only the tools' own mods may do (%s): an update keeps the shipped version's powers, never "
                "more (no compiled mod code comes through an update)" % (title, ", ".join(extra)))
    return None
