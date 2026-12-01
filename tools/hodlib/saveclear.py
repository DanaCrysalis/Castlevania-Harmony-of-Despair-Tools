"""Clear Save Data Options (the Mod Loader's dialog): what the game save keeps for the tools' content, in groups the
player ticks, and the clear itself. Offline only (the game closed); one backup of savedata.dat and one zip of the mod
save files it touches, before anything changes.

The save (savedata.dat, 15,104 bytes, docs/research/SAVE_NUMBER_KEYED_FIELDS.md) holds things by number. The numbers
of the tools' content are the save's own record (numbers.json next to the save, saveremap.py, UUID piece C2), so every
group reads the save in the numbering it is really in (a chapter moved since the last start is still at its old
number in the save); a save with no record yet is read in this install's numbering.

Groups (keys "<group>:<what>"):
  chapter:N   a custom chapter (numbers above the official ones, 12-32): high scores and best times (Normal, Hard),
              music choices; cleared flags only with "uncleared";
  official:N  a base-game or official DLC chapter (1-11), the same fields: base-game progress, listed apart;
  music:N     a chapter's remembered music choices only (keys and flags, savemusic.py);
  seat:ID     a new character's 290 bytes at id 12-15 (charsave.FIELDS: equipment, play time, counters, mastery,
              colour; the "equipment initialised" flag 0 gives it its default equipment again). Id 16 is the base
              game's hidden Axe Armor: never offered;
  rows:U32:UUID  a character's rows kept in a mod's save folder while it has no seat (character_rows.bin, S6);
  items:OWNER the inventory bytes of a mod's items, the equipped slots holding them, and their mastery points
              (saveremap.apply with a clear plan: the same reset the remap gives a number nobody has);
  kills:OWNER a custom chapter's own enemies' kill counts (enemy records 56+);
  store:U32:XUID[:debug]  a mod's save folder for this profile (modstores: store.json, and its character rows).
Nothing of the base game's own items, characters 1-11 and 16, gold, options or official enemies is ever touched.
"""
import os
import shutil
import struct
import time
import uuid

from . import charsave, identity, itemslots, modstores, saveremap as sr

OFFICIAL_LAST = 11        # (base game 1-6 + the official map DLC chapters 7-11: modloader.RESERVED)
SEATS = charsave.SEATS    # (12-15; 16 is Axe Armor's)
MUSIC_SLOTS = ("stage", "boss", "extra")
FIRST_CUSTOM_RECORD = 56  # (enemy records below are the base game's: SAVE_NUMBER_KEYED_FIELDS §3.4)


class ClearError(ValueError):
    pass


# ------------------------------------------------------------------ the save's numbering
def save_numbering(save_path, xuid, data_dir, data, numbers_now):
    """The numbering the save is in -> (numbers, from_record). Read only: the record (or a loader-data record not yet
    moved next to the save), its pending change resolved by the save's sha256; numbers_now when there is none."""
    paths = [sr.snapshot_path(data_dir, xuid, save_path), sr.legacy_snapshot_path(data_dir, xuid, save_path)]
    for p in paths:
        if os.path.isfile(p):
            snap = sr.load_snapshot(p)   # (RemapError: a damaged record; the caller says so)
            nums = sr.resolve_pending(snap, sr.sha256(data))
            if nums is not None:
                return nums, True
    return numbers_now or {}, False


def pending_change(save_path, xuid, data_dir):
    """Whether the save's record holds an interrupted number change (a start stopped mid-remap): a clear then would
    change the save's sha256, which the next start reads as "the change was written"."""
    for p in (sr.snapshot_path(data_dir, xuid, save_path), sr.legacy_snapshot_path(data_dir, xuid, save_path)):
        if os.path.isfile(p):
            snap = sr.load_snapshot(p)
            return bool(snap and snap.get("pending"))
    return False


# ------------------------------------------------------------------ what each field holds
def _chapter_state(data, n):
    """{"score": [n, h], "time": [n, h], "music": [slot names], "cleared": [n, h]} of chapter n."""
    sc = [struct.unpack_from(">i", data, sr.HIGH_SCORE + 8 * (n - 1) + 4 * h)[0] for h in (0, 1)]
    tm = [struct.unpack_from(">i", data, sr.BEST_TIME + 8 * (n - 1) + 4 * h)[0] for h in (0, 1)]
    mu = [MUSIC_SLOTS[s] for s in range(3) if struct.unpack_from(">I", data, sr.MUSIC + 12 * (n - 1) + 4 * s)[0]
          or data[sr.MUSIC_SET + 3 * (n - 1) + s]]
    cl = [data[sr.CLEARED + 2 * (n - 1) + h] for h in (0, 1)]
    return {"score": sc, "time": tm, "music": mu, "cleared": cl}


def _time_text(t):
    return "%d:%02d.%02d" % (t // 6000, t // 100 % 60, t % 100)


def _records_text(st):
    parts = []
    for h, what in ((0, "Normal"), (1, "Hard")):
        bits = []
        if st["score"][h] != sr.NO_SCORE:
            bits.append("score %d" % st["score"][h])
        if st["time"][h] != sr.NO_TIME:
            bits.append("best time %s" % _time_text(st["time"][h]))
        if bits:
            parts.append("%s: %s" % (what, ", ".join(bits)))
    return parts


def _chapter_item(key, label, data, n, group):
    st = _chapter_state(data, n)
    rec = _records_text(st)
    has_records = bool(rec) or bool(st["music"])
    what = rec + (["music choices (%s) back to the stage's own" % ", ".join(st["music"])] if st["music"] else [])
    cleared = [w for h, w in ((0, "Normal"), (1, "Hard")) if st["cleared"][h]]
    return {"key": key, "group": group, "chapter": n, "label": label,
            "change": ["chapter %s: %s" % (label, "; ".join((["records reset (%s)" % "; ".join(rec)] if rec else []) + (
                ["music choices (%s) back to the stage's own" % ", ".join(st["music"])] if st["music"] else [])))]
            if what else [],
            "cleared": cleared, "empty": not has_records and not cleared,
            "detail": "; ".join(what) if what else ("only its cleared marks" if cleared else "nothing saved")}


def _music_item(n, label, data):
    st = _chapter_state(data, n)
    if not st["music"]:
        return None
    return {"key": "music:%d" % n, "chapter": n, "label": label, "empty": False,
            "detail": "remembered music for %s" % ", ".join(st["music"]),
            "change": ["chapter %d's music choices (%s) back to the stage's own" % (n, ", ".join(st["music"]))]}


def _owned_items(data, numbers):
    """[(kind, uuid, index, copies, equipped)] of every numbered (registry, pinned or fixed) item the save has: an
    inventory byte or an equipped slot."""
    equipped = {}
    for i in range(sr.CHARS * sr.EQUIP_WORDS):
        w = struct.unpack_from(">I", data, sr.EQUIP + 4 * i)[0]
        if w:
            equipped[w] = equipped.get(w, 0) + 1
    out = []
    fixed = {}   # (Nathan's cards never move: theirs whether the registry lists them or not)
    for u, (_m, kind, idx) in itemslots.FIXED.items():
        fixed.setdefault(kind, {})[u] = idx
    for kind in sr.ITEM_KINDS:
        k = itemslots.KINDS[kind]
        entries = dict(fixed.get(kind) or {})
        taken = set(entries.values())
        entries.update({u: i for u, i in (numbers.get(kind) or {}).items() if i not in taken})
        for u, idx in sorted(entries.items(), key=lambda kv: kv[1]):
            if not isinstance(idx, int) or not k.official <= idx < k.count:
                continue   # (never an official number)
            iid = k.base + idx
            inv = data[sr.INVENTORY + iid] if iid < sr.INVENTORY_SIZE else 0
            if inv or equipped.get(iid):
                out.append((kind, u, idx, inv >> 4, equipped.get(iid, 0)))
    return out


def item_owner(u, kind, index, owner):
    """The mod that owns an item: a fixed item's or a pin's mod (itemslots), else owner(u) (the catalog's)."""
    if u in itemslots.FIXED:
        return itemslots.FIXED[u][0]
    by = itemslots.PINS.get(kind, {})
    if index in by and itemslots.pin_uuid(by[index], kind, index) == u:
        return by[index]
    return owner(u)


# ------------------------------------------------------------------ the options
def options(data, numbers, name, owner, chapter_title=None, rows_files=(), stores=(), xuid=""):
    """The dialog's groups for one save -> [group]. data: the save's bytes; numbers: save_numbering(); name(uuid) ->
    display name or None; owner(uuid) -> owning mod/level uuid or None; chapter_title(n) -> this install's title of
    chapter n or None; rows_files: [(uuid32 or "_characters", path, {char uuid: entry})] (character_rows.bin of this
    profile); stores: modstores.list_stores entries of this profile.
    A group: {"id", "title", "about", "items": [{"key", "label", "detail", "change": [lines], "empty"}], ...}."""
    if len(data) != sr.SAVE_SIZE:
        raise ClearError("the save is %d bytes, not %d" % (len(data), sr.SAVE_SIZE))
    chapter_title = chapter_title or (lambda n: None)

    def nm(u, fallback=None):
        return name(u) or fallback or identity.short(u)

    by_number = {}
    for u, n in (numbers.get("chapter") or {}).items():
        if isinstance(n, int) and 1 <= n <= sr.CHAPTERS:
            by_number[n] = u

    def chapter_label(n):
        u = by_number.get(n) if n > OFFICIAL_LAST else None
        t = chapter_title(n)
        if u:
            return "%d. %s" % (n, nm(u, t))
        return "%d. %s" % (n, t or ("Chapter %d" % n))

    groups = []
    # Custom chapters
    items = [_chapter_item("chapter:%d" % n, chapter_label(n), data, n, "chapter")
             for n in range(OFFICIAL_LAST + 1, sr.CHAPTERS + 1)]
    items = [it for it in items if not it["empty"] or by_number.get(it["chapter"]) or chapter_title(it["chapter"])]
    groups.append({"id": "chapter", "title": "Custom chapters", "items": items, "uncleared_option": True,
                   "about": "High scores and best times (Normal and Hard) and the remembered music of the chapter "
                            "numbers above the official ones (12-32), e.g. after a new mod takes a chapter's number. "
                            "Its cleared marks stay unless you tick the option below."})
    # Music remembering
    items = [it for it in (_music_item(n, chapter_label(n), data) for n in range(OFFICIAL_LAST + 1, sr.CHAPTERS + 1))
             if it]
    groups.append({"id": "music", "title": "Music remembering", "items": items,
                   "about": "The music the game remembers choosing for each custom chapter (stage, boss and extra "
                            "track). Cleared, the chapter plays its stage's own music until another is chosen. Scores "
                            "and times are not changed. The base-game chapters' music is in the base-game group."})
    # New characters (ids 12-15)
    holder = {}
    for u, s in (numbers.get(charsave.KIND) or {}).items():
        if s in SEATS:
            holder[s] = u
    items = []
    for s in SEATS:
        rows = charsave.read_rows(data, s)
        if not any(rows):
            continue
        u = holder.get(s)
        if u:
            who = nm(u)
        elif s == 12 and charsave.KIND not in numbers:
            who = "Nathan (from the save's contents)"
        else:
            who = "no character holds it now (left from an earlier one)"
        items.append({"key": "seat:%d" % s, "label": "Id %d: %s" % (s, who), "empty": False,
                      "detail": "equipment, mastery, play time, counters and colour of id %d" % s,
                      "change": ["id %d (%s): equipment, mastery points, play time, counters and colour reset (it "
                                 "gets its default equipment the next time it is picked)" % (s, who)]})
    for owner32, path, entries in rows_files:
        where = "the kept rows file" if owner32 == charsave.FALLBACK else "its mod's save folder"
        for u, e in sorted(entries.items()):
            label = nm(u, e.get("name") if isinstance(e.get("name"), str) else None)
            items.append({"key": "rows:%s:%s" % (owner32, u), "label": "%s (kept while it has no seat)" % label,
                          "empty": False, "detail": "its progress kept in %s" % where,
                          "change": ["%s: the progress kept for it while it has no seat (in %s) is deleted; it starts "
                                     "fresh when it next gets a seat" % (label, where)]})
    groups.append({"id": "seat", "title": "New characters (ids 12-15)", "items": items,
                   "about": "What the save keeps per new character: Nathan and other mods' characters play at ids "
                            "12-15. Id 16 is the base game's hidden Axe Armor (not a mod's), so the list stops at 15 and "
                            "16 is never cleared. Items they own are shared with everyone: see Mod items."})
    # Mod items
    per = {}
    for kind, u, idx, copies, eq in _owned_items(data, numbers):
        o = item_owner(u, kind, idx, owner) or ""
        per.setdefault(o, []).append((kind, u, idx, copies, eq))
    items = []
    for o, its in sorted(per.items(), key=lambda kv: (not kv[0], nm(kv[0]) if kv[0] else "")):
        names = ["%s%s" % (nm(u, "%s %d" % (kind, idx)), " ×%d" % c if c > 1 else "") for kind, u, idx, c, _e in its]
        shown = ", ".join(names[:6]) + (" and %d more" % (len(names) - 6) if len(names) > 6 else "")
        label = nm(o) if o else "Items whose mod isn't known"
        eq = sum(e for *_r, e in its)
        items.append({"key": "items:%s" % (o or "unknown"), "label": label, "empty": False,
                      "detail": "%d item%s: %s" % (len(its), "" if len(its) == 1 else "s", shown),
                      "change": ["%s: items taken out of the inventory (%s)%s, and their mastery points reset" % (
                          label, shown, "; %d equipped slot%s emptied" % (eq, "" if eq == 1 else "s") if eq else "")]})
    groups.append({"id": "items", "title": "Mod items", "items": items,
                   "about": "The items mods add (item slots, Nathan's cards and weapons, the CotM souls...): how many "
                            "you own, the equipment slots holding them and their mastery points. The base game's "
                            "items are never touched."})
    # Custom enemies' kill counts
    per = {}
    for u, r in (numbers.get("enemy_record") or {}).items():
        if not isinstance(r, int) or not FIRST_CUSTOM_RECORD <= r < sr.RECORDS:
            continue
        k = struct.unpack_from(">I", data, sr.KILLS + 4 * r)[0]
        if k:
            per.setdefault(owner(u) or "", []).append((u, r, k))
    items = []
    for o, es in sorted(per.items(), key=lambda kv: (not kv[0], nm(kv[0]) if kv[0] else "")):
        label = nm(o) if o else "Enemies whose chapter isn't known"
        total = sum(k for *_r, k in es)
        items.append({"key": "kills:%s" % (o or "unknown"), "label": label, "empty": False,
                      "detail": "%d kill%s of %d enemy type%s" % (total, "" if total == 1 else "s", len(es),
                                                                   "" if len(es) == 1 else "s"),
                      "change": ["%s: kill counts of its own enemies back to 0 (%d kills)" % (label, total)]})
    groups.append({"id": "kills", "title": "Custom enemies' kill counts", "items": items,
                   "about": "How many of a custom chapter's own enemies you defeated (the enemy list's counts). The "
                            "base game's and official DLC's enemies are never touched."})
    # Mod save data
    items = []
    for e in stores:
        if e.get("kind") not in ("store", "debug") or (xuid and e.get("xuid", "").upper() != xuid.upper()):
            continue
        dbg = e["kind"] == "debug"
        key = "store:%s:%s%s" % (e["uuid32"], e["xuid"], ":debug" if dbg else "")
        what = "%d value%s" % (e.get("keys") or 0, "" if e.get("keys") == 1 else "s") if e.get("status") == "ok" \
            else (e.get("status") or "files")
        label = "%s%s" % (e.get("name") or e["uuid32"][:8], " (debug store)" if dbg else "")
        items.append({"key": key, "label": label, "empty": False,
                      "detail": "its save folder for this profile (%s)%s" % (what, "" if e.get("installed")
                                                                            else ", mod not installed here"),
                      "change": ["%s: its save folder for this profile is deleted (its own progress%s)" % (
                          label, " and the rows it keeps for its characters" if not dbg else "")]})
    groups.append({"id": "store", "title": "Mod save data", "items": items,
                   "about": "Game mods' own progress, kept next to the game save (hodmods\\<mod>-SAVES). A mod's "
                            "folder also holds the progress of its characters while they have no seat."})
    # Base-game progress (last, off by default)
    items = [_chapter_item("official:%d" % n, chapter_label(n), data, n, "official") for n in range(1, OFFICIAL_LAST + 1)]
    items = [it for it in items if not it["empty"]]
    for n in range(1, OFFICIAL_LAST + 1):   # (a base chapter's music on its own, here and never in the music group)
        it = _music_item(n, chapter_label(n) + " (music only)", data)
        if it:
            items.append(it)
    groups.append({"id": "official", "title": "Base-game chapters (your own progress)", "base_game": True,
                   "items": items, "uncleared_option": True,
                   "about": "The base game's and official DLC's chapters 1-11: high scores, best times, music. This is "
                            "your own base-game progress, not mod content: only tick it if you mean it."})
    return groups


# ------------------------------------------------------------------ the clear
def plan_clear(data, numbers, keys, groups, owner, uncleared=False):
    """The new save bytes for the ticked keys -> (bytearray, rows {(owner32): {uuids}}, store keys, [change lines]).
    Only keys the groups offer are used (anything else: ClearError)."""
    offered = {it["key"]: it for g in groups for it in g["items"]}
    unknown = [k for k in keys if k not in offered]
    if unknown:
        raise ClearError("not offered for this save (the dialog is out of date: open it again): %s"
                         % ", ".join(unknown[:3]))
    out = bytearray(data)
    p = sr.Plan()
    rows, stores, lines = {}, [], []
    unc = uncleared if isinstance(uncleared, dict) else {"chapter": bool(uncleared), "official": bool(uncleared)}
    for k in keys:
        it = offered[k]
        what, _, rest = k.partition(":")
        if what in ("chapter", "official"):
            n = int(rest)
            for h in (0, 1):
                struct.pack_into(">i", out, sr.HIGH_SCORE + 8 * (n - 1) + 4 * h, sr.NO_SCORE)
                struct.pack_into(">i", out, sr.BEST_TIME + 8 * (n - 1) + 4 * h, sr.NO_TIME)
            out[sr.MUSIC + 12 * (n - 1):sr.MUSIC + 12 * n] = bytes(12)
            out[sr.MUSIC_SET + 3 * (n - 1):sr.MUSIC_SET + 3 * n] = bytes(3)
            ln = list(it["change"])
            if unc.get(what) and it.get("cleared"):
                out[sr.CLEARED + 2 * (n - 1):sr.CLEARED + 2 * n] = bytes(2)
                ln.append("chapter %s marked not cleared (%s)" % (it["label"], ", ".join(it["cleared"])))
            lines += ln
        elif what == "music":
            n = int(rest)
            out[sr.MUSIC + 12 * (n - 1):sr.MUSIC + 12 * n] = bytes(12)
            out[sr.MUSIC_SET + 3 * (n - 1):sr.MUSIC_SET + 3 * n] = bytes(3)
            lines += it["change"]
        elif what == "seat":
            s = int(rest)
            if s not in SEATS:
                raise ClearError("id %d is not a new character's" % s)
            charsave.write_rows(out, s, bytes(charsave.ROW_SIZE))
            lines += it["change"]
        elif what == "rows":
            o32, _, u = rest.partition(":")
            rows.setdefault(o32, set()).add(u)
            lines += it["change"]
        elif what == "items":
            o = "" if rest == "unknown" else rest
            for kind, u, idx, _c, _e in _owned_items(data, numbers):
                if (item_owner(u, kind, idx, owner) or "") == o:
                    p.clear.setdefault(kind, set()).add(idx)
            lines += it["change"]
        elif what == "kills":
            o = "" if rest == "unknown" else rest
            for u, r in (numbers.get("enemy_record") or {}).items():
                if isinstance(r, int) and FIRST_CUSTOM_RECORD <= r < sr.RECORDS and (owner(u) or "") == o:
                    p.clear.setdefault("enemy_record", set()).add(r)
            lines += it["change"]
        elif what == "store":
            stores.append(rest)
            lines += it["change"]
    if p:
        out = sr.apply(out, p)
    return out, rows, stores, lines


def backup_save(path, data_dir, data):
    """A copy of the save in <loader data>/save_backups (the same folder the old Clear used) -> its path."""
    folder = os.path.join(data_dir, "save_backups")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, "savedata_%s_%s_clear.dat" % (time.strftime("%Y%m%d-%H%M%S"), uuid.uuid4().hex[:6]))
    sr._write_atomic(dest, bytes(data))
    return dest


def clear(save_path, xuid, data_dir, root, keys, numbers, groups, owner, uncleared=False, rows_files=(),
          write_save=None):
    """Clear the ticked keys of one save. The caller has checked that no game runs; this holds store.lock (the game's
    proxy holds it from boot; numbers.json, the rows files and the stores are next to the save) for the whole change.
    One backup of the save and one zip of the mod files it changes or deletes, before anything is written.
    -> {"backup", "mods_backup", "lines"}."""
    if not keys:
        raise ClearError("tick what to clear")
    with modstores.StoreLock(root):
        try:
            if pending_change(save_path, xuid, data_dir):
                raise ClearError("this save's number update was interrupted: press Start once (it finishes it), then "
                                 "clear")
        except sr.RemapError as e:
            raise ClearError(str(e)) from None
        with open(save_path, "rb") as f:
            data = f.read()
        if len(data) != sr.SAVE_SIZE:
            raise ClearError("unexpected save size %d (expected %d)" % (len(data), sr.SAVE_SIZE))
        new, rows, store_keys, lines = plan_clear(data, numbers, keys, groups, owner, uncleared)
        # the mod files: rows files to rewrite, store folders to delete
        files = {o32: (path, entries) for o32, path, entries in rows_files}
        dirs = []
        for k in store_keys:
            u32, x, *dbg = k.split(":")
            d = modstores.store_dir(root, u32, x, debug=bool(dbg))
            if os.path.isdir(d) and not modstores._is_reparse(d):
                dirs.append(d)
        rewrite = []
        for o32, us in rows.items():
            path, entries = files[o32]
            if any(os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(d)) + os.sep)
                   for d in dirs):
                continue   # (its folder goes whole)
            rewrite.append((path, {u: e for u, e in entries.items() if u not in us}))
        backup = backup_save(save_path, data_dir, data) if bytes(new) != data else ""
        mods_backup = modstores._backup(root, "clear-options", [p for p, _e in rewrite] + dirs) if rewrite or dirs \
            else ""
        if bytes(new) != data:
            (write_save or sr._write_atomic)(save_path, bytes(new))
        for path, left in rewrite:
            if left:
                charsave.write_file(path, left)
            else:
                os.remove(path)
                try:   # (its profile folder, when the rows were all it held)
                    os.rmdir(os.path.dirname(path))
                except OSError:
                    pass
        for d in dirs:
            shutil.rmtree(d)
        return {"backup": backup, "mods_backup": mods_backup, "lines": lines}


def rows_files(root, xuid):
    """[(uuid32 or "_characters", path, {char uuid: entry})] of this profile's character_rows.bin files (read only).
    A damaged one is left out and named in the second value: ([...], [problem])."""
    out, bad = [], []
    b = modstores.base(root)
    if not os.path.isdir(b) or modstores._is_reparse(b):
        return out, bad
    cands = []
    for n in sorted(os.listdir(b)):
        m = modstores.SAVES_RE.match(n)
        if m:
            cands.append((m.group(1), os.path.join(b, n, xuid.upper(), charsave.ROWS_FILE)))
    cands.append((charsave.FALLBACK, os.path.join(b, charsave.FALLBACK, xuid.upper(), charsave.ROWS_FILE)))
    for o32, p in cands:
        if not os.path.isfile(p):
            continue
        try:
            entries = charsave.load_file(p)
        except charsave.CharSaveError as e:
            bad.append(str(e))
            continue
        if entries:
            out.append((o32, p, entries))
    return out, bad
