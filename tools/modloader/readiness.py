"""How each player in a Steam room stands against the host's setup: the host's chapters and game mods they are
missing (by name), and the ones they have but that are not fully configured for play. Shown to everyone in the room,
under each player's name.

Information only, never a block or a kick (the user's rule: HoD's networking doesn't need the same mods). A game mod
can be installed and still not fully configured for play: it needs files from the player's own games (a disc or ROM
they own) that they haven't chosen or don't have, it needs clone building, or it can't run in their game. The room
says only "not fully configured for play", never why (the player's own Mod Loader tells them why; the room doesn't).

Each player puts their own row in their lobby member data under READY_KEY, after checking the host's list (an older
Mod Loader neither writes nor reads it, so both sides stay as they were; its players show no row):

  {"v": 1, "set": "<the host's set code it was checked against>", "rows": [[title, kind], ...], "more": N}

  kind  "missing"  the host's chapter or game mod is not among theirs
        "setup"    they have it, but it is not fully configured for play
        "version"  they have another version of the game mod
  more  how many rows did not fit (Steam's member data is small)

Everyone shows only rows checked against the host's set code as it is now (the host's own "set" member data): an
older one is stale, and the player checks the new list within seconds.
"""
import json

READY_KEY = "ready"
READY_MAX = 2400          # bytes of JSON (Steam's member data holds 8 KB; the setup summary takes up to 6000)
KINDS = ("missing", "setup", "version")
TITLE_CUT, MOST = 48, 60
NAMES = {"missing": "missing", "setup": "not fully configured for play", "version": "a different version of"}


def _cut(s, n):
    return " ".join(str(s or "").split())[:n]


# ---------------------------------------------------------------- the player's own side (with reasons: theirs only)
def cant_from_report(report):
    """[{id, title, kind, detail}]: the game mods of a mod list's check (modloader.check_list) this player has but
    can't turn on (kind files / no-files / unusable), with why: for the player's own messages, never sent."""
    out = []
    for g in report.get("game_mods") or []:
        if g.get("status") == "needs-files":
            out.append({"id": g.get("local") or g.get("id"), "title": g.get("title") or g.get("id"),
                        "kind": "no-files" if g.get("declined") else "files",
                        "detail": " and ".join(g.get("sources") or []) or "games"})
        elif g.get("status") == "unusable":
            out.append({"id": g.get("local") or g.get("id"), "title": g.get("title") or g.get("id"),
                        "kind": "unusable", "detail": g.get("why") or ""})
    return out


def player_line(c):
    """What the player sees of one entry of cant_from_report()."""
    if c["kind"] == "files":
        return "%s needs files from your own %s, not chosen yet: choose them in its settings (the gear)" % (c["title"], c["detail"])
    if c["kind"] == "no-files":
        return "%s needs files from your own %s, which you said you don't have: it stays off" % (c["title"], c["detail"])
    return "%s: %s" % (c["title"], c["detail"])   # (detail: "it can't be on in your game: ...")


# ---------------------------------------------------------------- the room's per-player rows (names only)
def rows_from_report(report):
    """[[title, kind]] of a check of the host's list: what the player is missing, has but not fully configured for
    play, or has in another version."""
    out = []
    for x in (report.get("chapters") or []) + (report.get("game_mods") or []):
        st = x.get("status")
        kind = "missing" if st in ("missing", "in-file") else "setup" if st in ("needs-files", "unusable") else \
            "version" if st == "other-version" else None
        if kind:
            out.append([_cut(x.get("title") or x.get("id"), TITLE_CUT) or "?", kind])
    return out


def encode(host_code, rows):
    """The member data text for a check against the host's list with set code host_code."""
    rows = [[_cut(t, TITLE_CUT), k] for t, k in rows if k in KINDS]
    keep, more = rows[:MOST], max(0, len(rows) - MOST)
    while True:
        text = json.dumps({"v": 1, "set": _cut(host_code, 12), "rows": keep, "more": more}, separators=(",", ":"),
                          ensure_ascii=False)
        if len(text.encode("utf-8")) <= READY_MAX or not keep:
            return text
        keep.pop()
        more += 1


def decode(text):
    """{"set", "rows": [[title, kind]], "more"} from a player's member data; None when missing or malformed (their
    bytes are not trusted)."""
    try:
        v = json.loads(text) if text and len(text) <= 2 * READY_MAX else None
        if not isinstance(v, dict) or v.get("v") != 1 or not isinstance(v.get("rows"), list):
            return None
        rows = []
        for t, k in v["rows"][:MOST]:
            if k in KINDS:
                rows.append([_cut(t, TITLE_CUT) or "?", k])
        more = v.get("more", 0)
        more = more if isinstance(more, int) and not isinstance(more, bool) and 0 <= more < 10000 else 0
        return {"set": _cut(v.get("set"), 12), "rows": rows, "more": more}
    except Exception:  # noqa: BLE001  (anything malformed: wrong shapes, deep nesting)
        return None


def room_lines(ready, host_code):
    """One player's row as the room shows it: None when unknown (no word, an older Mod Loader, or checked against an
    older host setup), [] when they have all of the host's setup, else lines like "missing: A, B"."""
    if not ready or not host_code or ready["set"] != host_code:
        return None
    out = []
    for k in KINDS:
        titles = [t for t, kk in ready["rows"] if kk == k]
        if titles:
            out.append("%s: %s" % (NAMES[k], ", ".join(titles)) if k != "version" else "%s %s" % (NAMES[k], ", ".join(titles)))
    if ready["more"]:
        out.append("and %d more" % ready["more"])
    return out
