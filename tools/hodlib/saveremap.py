"""The game save's remap when numbers move (docs/research/UUID_IDENTITY_DESIGN.md §6, decision D2; piece C2).

The save (savedata.dat, 15,104 bytes, big-endian, no checksum) holds things by their game number: items by item id,
mastery by an item's index within its kind, chapter records by chapter number, kill counts by enemy record. The
fields are mapped in docs/research/SAVE_NUMBER_KEYED_FIELDS.md (P0). The tools number things per install by UUID
(identity.json "numbers", item_slots.json); a number can move (another PC's save, a reinstall, an official DLC
installed later).

Per save, <content root>/hodmods/_profiles/<XUID>/numbers.json, next to the save, records the numbering it is in now
(every install that plays the save reads it; MOD_SAVE_DATA_DESIGN §6.1. C2 first kept it per install in
<loader data>/hodmods/_profiles/<xuid>/<save key>/: migrate_snapshot moves it once. The caller holds store.lock):

    {"version": 1, "numbers": {kind: {uuid: number}}, "save_sha256": "...", "updated": "...",
     "pending": {"to": {kind: {uuid: number}} or null, "save_sha256_before": "..."}}   (pending: only mid-change)

Kinds: the item kinds of itemslots.KINDS (number = index within the kind), "chapter" (1-32), "enemy_record" (the
kill-count index), and any other kind (kept as is: "package"; "character" is CHARACTER_SLOTS S6's, through `hooks`).

At each start (the game is closed), remap_profile() takes the snapshot's numbering B and this start's N:
  1. numbers.json gets "pending" (N and the save's sha256 before);
  2. the save is rewritten from a copy, all moves at once (swaps and chains work); a number N gives to a UUID that
     had none in B, and a number a UUID moved away from that nothing has now, are cleared; the old save is kept in
     <loader data>/save_backups/<xuid>-<date>-remap.dat; temp + replace;
  3. numbers.json = N (plus B's entries for things that are off, whose numbers nothing has now), no "pending".
A pending entry found at a start is resolved first by the save's sha256 (unchanged: B; anything else: the new one).
With no snapshot, nothing is remapped and the snapshot starts from N (with a note, once).
Things that are off keep their bytes at their old numbers; pinned and official numbers are never touched.
"""
import datetime
import hashlib
import json
import os
import re
import struct
import uuid
import zipfile

from . import identity, itemslots

SAVE_SIZE = 0x3B00                # 15,104
SNAPSHOT_VERSION = 1
SNAPSHOT_FILE = "numbers.json"
TITLE_ID = "58410A7A"
BUNDLE_EXT = ".hodsave"           # an exported save: savedata.dat + numbers.json + hodsave.json (zip)
BUNDLE_SAVE, BUNDLE_NUMBERS, BUNDLE_INFO = "savedata.dat", "numbers.json", "hodsave.json"

# (offsets: SAVE_NUMBER_KEYED_FIELDS.md §2)
CHARS = 16
EQUIP, EQUIP_WORDS = 0x0028, 15          # u32[16][15]: item ids, 0 = empty
INVENTORY, INVENTORY_SIZE = 0x03E8, 8331  # u8 per item id: copies << 4 | flags
MASTERY, MASTERY_SLOTS = 0x2638, 50       # u32[16][50]: by an item's index within its kind
HIGH_SCORE, BEST_TIME = 0x32DC, 0x33DC    # s32[32][2] each (normal, hard): -1 / 600000 = none
MUSIC, MUSIC_SET = 0x34DC, 0x365C         # u32[32][3] cue keys, u8[32][3] flags
CLEARED = 0x36BC                          # u8[32][2]
LAST_CHAPTER = 0x36FC                     # u8: a chapter number
KILLS, RECORDS = 0x3700, 256              # u32[256] by enemy record
CHAPTERS = 32
NO_SCORE, NO_TIME = -1, 600000

ITEM_KINDS = tuple(itemslots.KINDS)
MASTERY_KINDS = ("subweapon", "glyph", "spirit", "beast")   # (the only kinds the game awards mastery for, §3.1)
# Characters known to use a mastery kind (the item rows' masks, ITEM_SLOTS_SPEC §3: glyph 0x20 = Shanoa, id 6). The
# others' masks aren't known: a kind's users are these plus every character with an item of that kind equipped.
KNOWN_USERS = {"glyph": {6}}
REMAPPED_KINDS = ITEM_KINDS + ("chapter", "enemy_record")

_KIND_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}\Z")
_SHA_RE = re.compile(r"^[0-9a-f]{64}\Z")


class RemapError(ValueError):
    pass


# ------------------------------------------------------------------ numberings
def _valid_range(kind, n):
    """Whether n is a number of this kind the remap handles (registry numbers; official ones are never in them)."""
    if kind in itemslots.KINDS:
        k = itemslots.KINDS[kind]
        return k.official <= n < k.count
    if kind == "chapter":
        return 1 <= n <= CHAPTERS
    if kind == "enemy_record":
        return 0 <= n
    return True


def clean_numbers(v, what="numbers"):
    """{kind: {uuid: number}} checked: kind words, canonical UUIDs, ints, one number per UUID and one UUID per number
    within a kind. Raises RemapError."""
    if not isinstance(v, dict):
        raise RemapError("%s is not an object" % what)
    out = {}
    for kind, entries in v.items():
        if not isinstance(kind, str) or not _KIND_RE.match(kind) or not isinstance(entries, dict):
            raise RemapError("%s: %r is not a kind of numbers" % (what, kind))
        got, seen = {}, set()
        for u, n in entries.items():
            if not identity.is_uuid(u) or isinstance(n, bool) or not isinstance(n, int) or n < 0:
                raise RemapError("%s: %s %r: %r is not a uuid and a number" % (what, kind, u, n))
            u = identity.parse(u)
            if u in got or n in seen:
                raise RemapError("%s: %s %d is given twice" % (what, kind, n))
            got[u] = n
            seen.add(n)
        out[kind] = got
    return out


def fixed_numbers():
    """{kind: set of numbers} the remap never moves or clears: the legacy pins (itemslots.PINS), fixed in code."""
    return {k: set(v) for k, v in itemslots.LEGACY.items()}


def current_numbers(item_registry, other=None):
    """This start's numbering: the item registry ({kind: {uuid: index}}, itemslots.load_registry) with the legacy
    pins, plus `other` ({kind: {uuid: number}}: identity.json's chapter, package and enemy_record)."""
    out = {}
    for kind, entries in (other or {}).items():
        if isinstance(entries, dict):
            out[kind] = dict(entries)
    for kind, entries in (item_registry or {}).items():
        if kind in itemslots.KINDS and isinstance(entries, dict):
            out[kind] = dict(entries)
    for kind, entries in itemslots.pins().items():
        held = set((item_registry or {}).get(kind, {}).values()) if isinstance((item_registry or {}).get(kind), dict) else set()
        # (a number the registry gives an item is that item's: a mod that took its pinned index over keeps it under its
        # own uuid. The legacy pin numbers are fixed (itemslots.fixed_numbers), so plan() never moves them and merge()
        # files an old record's pin entry under the item: the pin is not a second owner)
        out.setdefault(kind, {}).update({u: n for u, n in entries.items() if n not in held})
    return clean_numbers(out, "this start's numbers")


def rename(old, aliases):
    """`old` (a save's numbering) with each alias {kind: {former uuid: uuid}} applied: an entry under a former uuid
    (a mod's pin before the mod moved its item onto item slots, itemslots.Registry.aliases) is filed under the item's
    uuid, unless the item already has one."""
    if not any((aliases or {}).values()) or not old:
        return old
    out = {k: dict(v) if isinstance(v, dict) else v for k, v in old.items()}
    for kind, pairs in aliases.items():
        b = out.get(kind)
        if not isinstance(b, dict):
            continue
        for fu, u in pairs.items():
            if fu in b and u not in b:
                b[u] = b.pop(fu)
    return out


def merge(old, new):
    """The numbering recorded after a start: `new`, plus the entries of `old` for UUIDs `new` doesn't have whose number
    nothing in `new` has (things that are off: their bytes stay at those numbers)."""
    out = {}
    for kind in sorted(set(old or {}) | set(new or {})):
        now = dict((new or {}).get(kind) or {})
        used = set(now.values())
        for u, n in ((old or {}).get(kind) or {}).items():
            if u not in now and n not in used:
                now[u] = n
                used.add(n)
        out[kind] = dict(sorted(now.items(), key=lambda kv: (kv[1], kv[0])))
    return out


class Plan:
    """What a remap does. moves[kind] = {old number: new number}; clear[kind] = numbers whose bytes are reset;
    moved = [(kind, uuid, old, new)] for the notes; dropped = [(kind, uuid, old, new)]: moved onto a number the save
    can't hold (mastery >= 50 is per character and noted only through `moved`; records >= 256)."""

    def __init__(self):
        self.moves, self.clear, self.moved, self.dropped = {}, {}, [], []

    def __bool__(self):
        return any(self.moves.values()) or any(self.clear.values())


def plan(old, new, fixed=None):
    """The remap from numbering `old` (B, the save's) to `new` (N, this start's), for the kinds the remap handles.
    A UUID in both at different numbers moves; a number N gives to a UUID B doesn't have is cleared; a number a UUID
    moved away from that nobody has in N is cleared. Fixed numbers are never touched."""
    p = Plan()
    fixed = fixed if fixed is not None else fixed_numbers()
    for kind in REMAPPED_KINDS:
        b, n = (old or {}).get(kind) or {}, (new or {}).get(kind) or {}
        fx = fixed.get(kind, set())
        b = {u: x for u, x in b.items() if _valid_range(kind, x) and x not in fx}
        n = {u: x for u, x in n.items() if _valid_range(kind, x) and x not in fx}
        moves, clear = {}, set()
        for u, x in n.items():
            if u in b:
                if b[u] != x:
                    moves[b[u]] = x
                    p.moved.append((kind, u, b[u], x))
            else:
                clear.add(x)   # (a newcomer at x: the old bytes there are not its)
        owned = set(n.values())
        for src in moves:
            if src not in owned:
                clear.add(src)   # (vacated: nothing has it now)
        clear -= set(moves.values())
        if moves:
            p.moves[kind] = moves
        if clear:
            p.clear[kind] = clear
    return p


# ------------------------------------------------------------------ the bytes
def _u32(data, off):
    return struct.unpack_from(">I", data, off)[0]


def _item_id(kind, index):
    return itemslots.KINDS[kind].base + index


def _kind_of_id(item_id):
    for k in itemslots.KINDS.values():
        if k.base <= item_id < k.base + k.count:
            return k.name
    return None


def mastery_users(data):
    """{mastery kind: set of character ids} whose mastery row the kind's slots are in: KNOWN_USERS plus each character
    with an item of that kind equipped (in this save, before the remap)."""
    out = {k: set(KNOWN_USERS.get(k, ())) for k in MASTERY_KINDS}
    for c in range(CHARS):
        for s in range(EQUIP_WORDS):
            kind = _kind_of_id(_u32(data, EQUIP + 60 * c + 4 * s))
            if kind in out:
                out[kind].add(c + 1)
    return out


def apply(data, p, users=None):
    """The save bytes with plan p applied (a new bytearray; `data` is not changed). users: {mastery kind: character
    ids} (default mastery_users(data))."""
    if len(data) != SAVE_SIZE:
        raise RemapError("the save is %d bytes, not %d" % (len(data), SAVE_SIZE))
    src = bytes(data)
    out = bytearray(src)
    users = users if users is not None else mastery_users(src)
    # Items: one id permutation over every item kind (inventory bytes and equipped words).
    id_moves, id_clear = {}, set()
    for kind in ITEM_KINDS:
        for o, n in p.moves.get(kind, {}).items():
            id_moves[_item_id(kind, o)] = _item_id(kind, n)
        id_clear |= {_item_id(kind, x) for x in p.clear.get(kind, ())}
    for o, n in id_moves.items():
        if n < INVENTORY_SIZE:
            out[INVENTORY + n] = src[INVENTORY + o] if o < INVENTORY_SIZE else 0
    for x in id_clear:
        if x < INVENTORY_SIZE:
            out[INVENTORY + x] = 0
    if id_moves or id_clear:
        for i in range(CHARS * EQUIP_WORDS):
            w = _u32(src, EQUIP + 4 * i)
            if w in id_moves:
                struct.pack_into(">I", out, EQUIP + 4 * i, id_moves[w])
            elif w in id_clear:
                struct.pack_into(">I", out, EQUIP + 4 * i, 0)
    # Mastery: per character, only for the kinds that character uses (the rows are shared by the four kinds).
    for kind in MASTERY_KINDS:
        moves, clear = p.moves.get(kind, {}), p.clear.get(kind, set())
        if not moves and not clear:
            continue
        for cid in sorted(users.get(kind, ())):
            if not 1 <= cid <= CHARS:
                continue
            row = MASTERY + 200 * (cid - 1)
            for o, n in moves.items():
                if n < MASTERY_SLOTS:
                    out[row + 4 * n:row + 4 * n + 4] = src[row + 4 * o:row + 4 * o + 4] if o < MASTERY_SLOTS else bytes(4)
                if o < MASTERY_SLOTS and o not in moves.values() and n >= MASTERY_SLOTS:
                    out[row + 4 * o:row + 4 * o + 4] = bytes(4)   # (moved past what the game keeps: lost)
            for x in clear:
                if x < MASTERY_SLOTS:
                    out[row + 4 * x:row + 4 * x + 4] = bytes(4)
    # Chapters: records, music rows, cleared flags; the last-chapter byte follows its chapter.
    moves, clear = p.moves.get("chapter", {}), p.clear.get("chapter", set())

    def rows(n):   # (offset, length) of each chapter-keyed field of chapter n
        return ((HIGH_SCORE + 8 * (n - 1), 8), (BEST_TIME + 8 * (n - 1), 8), (MUSIC + 12 * (n - 1), 12),
                (MUSIC_SET + 3 * (n - 1), 3), (CLEARED + 2 * (n - 1), 2))
    for o, n in moves.items():
        for (so, ln), (do, _) in zip(rows(o), rows(n)):
            out[do:do + ln] = src[so:so + ln]
    for x in clear:
        for h in (0, 1):
            struct.pack_into(">i", out, HIGH_SCORE + 8 * (x - 1) + 4 * h, NO_SCORE)
            struct.pack_into(">i", out, BEST_TIME + 8 * (x - 1) + 4 * h, NO_TIME)
        out[MUSIC + 12 * (x - 1):MUSIC + 12 * x] = bytes(12)
        out[MUSIC_SET + 3 * (x - 1):MUSIC_SET + 3 * x] = bytes(3)
        out[CLEARED + 2 * (x - 1):CLEARED + 2 * x] = bytes(2)
    if src[LAST_CHAPTER] in moves:
        out[LAST_CHAPTER] = moves[src[LAST_CHAPTER]]
    # Kill counts.
    moves, clear = p.moves.get("enemy_record", {}), p.clear.get("enemy_record", set())
    for o, n in moves.items():
        if n < RECORDS:
            out[KILLS + 4 * n:KILLS + 4 * n + 4] = src[KILLS + 4 * o:KILLS + 4 * o + 4] if o < RECORDS else bytes(4)
    for x in clear | {o for o, n in moves.items() if n >= RECORDS and o not in moves.values()}:
        if x < RECORDS:
            out[KILLS + 4 * x:KILLS + 4 * x + 4] = bytes(4)
    return out


# ------------------------------------------------------------------ numbers from before any record
# Items a mod kept at another index before the Mod Loader numbered it, with no numbers.json saying so: {kind: {item
# uuid: former index}}. The familiar cards of Dana's CVHDmods familiars (before the loader: souls 111-115, items
# 0x6E2-0x6E6, FAMILIARS_PORT.md R3); the loader numbers them above the CotM pins 116-118 (itemslots.assign: above
# every taken index), so a player's old cards showed as "Unused slot" (Dana's report, 2026-12-03).
FORMER_NUMBERS = {"soul": {
    "db7a09ad-75e0-55bc-a5db-35b248a809a8": 111,   # Bat
    "0d680d9b-1f26-5c95-a146-e591f25fa17a": 112,   # Ghost
    "3b123093-fb0a-5861-90b6-71faee5703a8": 113,   # Faerie
    "e6a19593-ecf1-5606-b42b-bf704f00e79b": 114,   # Demon
    "65755b66-9c8f-5f92-99bd-8627d957990f": 115,   # Sword
}}
COPIES_MAX = 9   # (the most copies of an item the game keeps: FAMILIARS_PORT.md "1 to 9 copies owned")


def former_numbers_hook(former=None, name=None):
    """A remap_profile hook: fn(data, old, after, xuid, save_path) -> [note]. Each item of `former` (FORMER_NUMBERS)
    that has a number in `after` (the record written: the loader numbers it, its mod on or off) and whose former index
    nothing in `after` has moves from the former index to that number: the copies are added (at most COPIES_MAX), the
    flags kept from both, and every equipment word holding the former id gets the new one. The former index is
    emptied, so the next start finds nothing there (no marker). Left alone: an item the loader never numbered, and a
    former index some item has now (its bytes are that item's). Item kinds without mastery only."""
    former = FORMER_NUMBERS if former is None else former
    for kind in former:
        if kind not in ITEM_KINDS or kind in MASTERY_KINDS:
            raise ValueError("former_numbers_hook: %s is not an item kind without mastery" % kind)

    def fn(data, old, after, xuid, save_path):
        notes = []
        for kind, items in sorted(former.items()):
            now = (after or {}).get(kind) or {}
            used = set(now.values())
            for u, src in sorted(items.items(), key=lambda kv: kv[1]):
                dst = now.get(u)
                if dst is None or src in used or not _valid_range(kind, dst):
                    continue
                a, b = _item_id(kind, src), _item_id(kind, dst)
                have, held = data[INVENTORY + a], data[INVENTORY + b]
                words = [i for i in range(CHARS * EQUIP_WORDS) if _u32(data, EQUIP + 4 * i) == a]
                if not have and not words:
                    continue
                if have:
                    copies = min(COPIES_MAX, (have >> 4) + (held >> 4))
                    data[INVENTORY + b] = copies << 4 | ((have | held) & 0x0F)
                    data[INVENTORY + a] = 0
                for i in words:
                    struct.pack_into(">I", data, EQUIP + 4 * i, b)
                notes.append("%s from before the Mod Loader moved to its number now (%s %d -> %d: %d copies%s)" % (
                    name(u) if name else u[:8], kind, src, dst, data[INVENTORY + b] >> 4,
                    ", equipped" if words else ""))
        return notes
    return fn


# ------------------------------------------------------------------ files
def sha256(data):
    return hashlib.sha256(bytes(data)).hexdigest()


def is_profile(xuid):
    return bool(re.match(r"^[0-9A-Fa-f]{16}\Z", xuid or ""))


def profile_dir(data_dir, xuid):
    if not is_profile(xuid):
        raise RemapError("%r is not a profile id" % xuid)
    return os.path.join(data_dir, "hodmods", "_profiles", xuid.upper())


def save_key(save_path):
    """The record's key for one save file: several game installs (content roots) can hold a save of one profile, each
    in its own numbering, so each has its own numbers.json (12 hex of the sha256 of its folder's normalised path)."""
    folder = os.path.normcase(os.path.abspath(os.path.dirname(save_path)))
    return hashlib.sha256(folder.encode("utf-8")).hexdigest()[:12]


def content_root_of(save_path, xuid):
    """The content root of a save at <root>/<xuid>/58410A7A/00000001/<folder>/savedata.dat, or None (another shape)."""
    folder = os.path.dirname(os.path.abspath(save_path))
    d1 = os.path.dirname(folder)
    d2 = os.path.dirname(d1)
    d3 = os.path.dirname(d2)
    if (os.path.basename(d1) != "00000001" or os.path.basename(d2).upper() != TITLE_ID
            or os.path.basename(d3).upper() != (xuid or "").upper()):
        return None
    return os.path.dirname(d3)


def legacy_snapshot_path(data_dir, xuid, save_path):
    """Where C2 first kept the record: <loader data>/hodmods/_profiles/<xuid>/<save key>/numbers.json (per install)."""
    return os.path.join(profile_dir(data_dir, xuid), save_key(save_path), SNAPSHOT_FILE)


def snapshot_path(data_dir, xuid, save_path):
    """The save's record, next to it: <content root>/hodmods/_profiles/<XUID>/numbers.json (MOD_SAVE_DATA_DESIGN §6.1:
    every install that plays this save reads the numbering it is really in). A save outside the game's layout keeps
    the per-install place (legacy_snapshot_path)."""
    profile_dir(data_dir, xuid)   # (checks the profile id)
    root = content_root_of(save_path, xuid)
    if root is None:
        return legacy_snapshot_path(data_dir, xuid, save_path)
    return os.path.join(root, "hodmods", "_profiles", xuid.upper(), SNAPSHOT_FILE)


def migrate_snapshot(data_dir, xuid, save_path):
    """The record's path, after moving a loader-data record there once (the first start with this code): copied when
    the new place has none, then renamed <name>.moved (or .unused when the new place already had one: another install
    moved its own first, and that one is the save's). -> the path."""
    new = snapshot_path(data_dir, xuid, save_path)
    old = legacy_snapshot_path(data_dir, xuid, save_path)
    if new == old or not os.path.isfile(old):
        return new
    try:
        if not os.path.exists(new):
            with open(old, "rb") as f:
                _write_atomic(new, f.read())
            os.replace(old, old + ".moved")
        else:
            os.replace(old, old + ".unused")
    except OSError as e:
        raise RemapError("the number record of your save could not be moved next to the save (%s)" % e) from None
    return new


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _write_atomic(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".%s.tmp" % uuid.uuid4().hex[:6]
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _json_bytes(d):
    return (json.dumps(d, indent=1, sort_keys=False) + "\n").encode("utf-8")


def read_snapshot_data(d, what="numbers.json"):
    """A numbers.json's content checked -> {"numbers", "save_sha256", "pending": None or {"to": numbers or None,
    "save_sha256_before"}}. Raises RemapError."""
    if not isinstance(d, dict) or d.get("version") != SNAPSHOT_VERSION:
        raise RemapError("%s is not a numbers record of this version" % what)
    pend = d.get("pending")
    # (numbers null: no record, only while a change is pending: an import over a save that had none)
    nums = None if d.get("numbers") is None and pend is not None else clean_numbers(d.get("numbers"), what)
    out = {"numbers": nums, "save_sha256": d.get("save_sha256"), "pending": None}
    if pend is not None:
        if not isinstance(pend, dict) or not _SHA_RE.match(str(pend.get("save_sha256_before", ""))):
            raise RemapError("%s: its pending change is damaged" % what)
        to = pend.get("to")
        out["pending"] = {"to": None if to is None else clean_numbers(to, what + " (pending)"),
                          "save_sha256_before": pend["save_sha256_before"]}
    return out


def load_snapshot(path):
    """numbers.json -> read_snapshot_data(), or None when there is none. Raises RemapError when it can't be read."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return None
    except OSError as e:
        raise RemapError("%s could not be read (%s)" % (path, e)) from None
    try:
        d = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise RemapError("%s is damaged" % path) from None
    return read_snapshot_data(d, path)


def write_snapshot(path, numbers, save_sha, pending=None):
    d = {"version": SNAPSHOT_VERSION, "numbers": numbers, "save_sha256": save_sha, "updated": _now()}
    if pending is not None:
        d["pending"] = pending
    _write_atomic(path, _json_bytes(d))


def resolve_pending(snap, save_sha):
    """The numbering the save is in, from a snapshot that may hold an interrupted change: the save unchanged since the
    change began -> the old numbers; anything else -> the change's (None: no record)."""
    if snap is None:
        return None
    pend = snap.get("pending")
    if not pend:
        return snap["numbers"]
    return snap["numbers"] if save_sha == pend["save_sha256_before"] else pend["to"]


def _backup(data_dir, xuid, data, why):
    folder = os.path.join(data_dir, "save_backups")
    os.makedirs(folder, exist_ok=True)
    base = "%s-%s-%s" % (xuid.upper(), datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), why)
    path = os.path.join(folder, base + ".dat")
    while os.path.exists(path):
        path = os.path.join(folder, "%s-%s.dat" % (base, uuid.uuid4().hex[:4]))
    _write_atomic(path, bytes(data))
    return path


# ------------------------------------------------------------------ notes
_KIND_TEXT = {"chapter": "chapter", "enemy_record": "kill-count record"}


def notes_of(p, name=None, limit=8):
    """Player-facing lines for what moved (D2's note): "Refectio moved from glyph 8 to 12"."""
    name = name or identity.short
    lines = []
    for kind, u, o, n in p.moved:
        lines.append("%s moved from %s %d to %d" % (name(u), _KIND_TEXT.get(kind, kind), o, n))
    if len(lines) > limit:
        lines = lines[:limit - 1] + ["%d more things moved" % (len(lines) - limit + 1)]
    return lines


# ------------------------------------------------------------------ at a start
def remap_profile(save_path, xuid, numbers_now, data_dir, name=None, hooks=(), aliases=None):
    """The §6 remap of one profile's save at a start (the game closed). numbers_now: this start's numbering
    (current_numbers). name(uuid) -> display name. hooks: [fn(data, old, new, xuid, save_path) -> [note]] run on the
    remapped bytes before they are written, in the same write (CHARACTER_SLOTS S6's character move, charsave.py); old
    is None for a save with no record yet; a hook may change `new` (the record written after) for its own kind; a
    hook raises to stop the start. aliases: {kind: {former uuid: uuid}} applied to the save's record first (rename).
    -> {"state": "new" | "same" | "remapped" | "skipped", "notes": [...], "backup": path or None}. Raises RemapError
    when the save or its record can't be written (the start must not go ahead: the save would be read in the wrong
    numbering)."""
    try:
        with open(save_path, "rb") as f:
            data = f.read()
    except OSError as e:
        return {"state": "skipped", "notes": ["your save %s could not be read (%s): items of mods were not checked"
                                              % (xuid, e)], "backup": None}
    if len(data) != SAVE_SIZE:
        return {"state": "skipped", "notes": ["your save %s is %d bytes, not %d: items of mods were not checked"
                                              % (xuid, len(data), SAVE_SIZE)], "backup": None}
    sha = sha256(data)
    notes = []
    snap_path = migrate_snapshot(data_dir, xuid, save_path)
    try:
        snap = load_snapshot(snap_path)
    except RemapError as e:
        snap = None
        try:   # (kept aside for a look; the save is treated as one with no record)
            os.replace(snap_path, snap_path + ".damaged-%s" % datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
        except OSError:
            pass
        notes.append("the number record of your save could not be read (%s): items of mods were not checked" % e)
    old = rename(resolve_pending(snap, sha), aliases)
    try:
        if old is None:   # (no record: nothing is remapped; the hooks still run, with old None)
            if not notes:
                notes.append("no number record for this save yet: items of mods were not checked (from now on, a "
                             "moved number updates your save)")
            p, after, new = Plan(), {k: dict(v) for k, v in numbers_now.items()}, bytearray(data)
        else:
            p = plan(old, numbers_now)
            after = merge(old, numbers_now)
            new = apply(data, p) if p else bytearray(data)
        for fn in hooks:   # (a hook may set `after`'s entries of its own kind: the record written)
            notes += list(fn(new, old, after, xuid, save_path) or ())
        if bytes(new) == data:
            if old is None or snap.get("pending") or after != snap["numbers"]:
                write_snapshot(snap_path, after, sha)
            return {"state": "new" if old is None else "same", "notes": notes, "backup": None}
        write_snapshot(snap_path, old, sha, pending={"to": after, "save_sha256_before": sha})   # (1)
        backup = _backup(data_dir, xuid, data, "remap")                                          # (2)
        _write_atomic(save_path, bytes(new))
        write_snapshot(snap_path, after, sha256(new))                                            # (3)
    except OSError as e:
        raise RemapError("your save could not be updated for items, chapters or enemies whose numbers moved (%s)"
                         % e) from None
    moved = notes_of(p, name)
    notes = (["your save was updated (backup kept: %s): " % os.path.basename(backup) + "; ".join(moved)]
             if moved else ["your save was updated for this start's numbers (backup kept: %s)"
                            % os.path.basename(backup)]) + notes
    return {"state": "remapped", "notes": notes, "backup": backup}


def remap_all(saves, numbers_now, data_dir, name=None, hooks=(), aliases=None):
    """remap_profile for each save [{"xuid", "path"}] -> notes (one profile's failure raises: RemapError). A folder
    that isn't a profile's (a copy such as "<xuid> - Copy") is not checked."""
    notes = []
    for s in saves:
        if not is_profile(s["xuid"]):
            notes.append("the save in %s is not in a profile's folder: not checked" % s["xuid"])
            continue
        notes += remap_profile(s["path"], s["xuid"], numbers_now, data_dir, name, hooks, aliases)["notes"]
    return notes


# ------------------------------------------------------------------ export / import ("Import a save")
def export_save(save_path, xuid, data_dir, dest):
    """A .hodsave of this profile's save: savedata.dat plus its numbers.json (the numbering it is in), for another
    PC's "Import a save". -> {"path", "numbers": bool}."""
    with open(save_path, "rb") as f:
        data = f.read()
    if len(data) != SAVE_SIZE:
        raise RemapError("the save is %d bytes, not %d" % (len(data), SAVE_SIZE))
    snap = load_snapshot(migrate_snapshot(data_dir, xuid, save_path))
    nums = resolve_pending(snap, sha256(data))
    tmp = dest + ".%s.tmp" % uuid.uuid4().hex[:6]
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(BUNDLE_SAVE, data)
            if nums is not None:
                z.writestr(BUNDLE_NUMBERS, _json_bytes({"version": SNAPSHOT_VERSION, "numbers": nums,
                                                        "save_sha256": sha256(data), "updated": _now()}))
            z.writestr(BUNDLE_INFO, _json_bytes({"version": 1, "xuid": xuid.upper(), "exported": _now()}))
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return {"path": dest, "numbers": nums is not None}


def read_bundle(src):
    """A save to import -> (save bytes, numbers or None): a .hodsave (with its numbers.json when it has one) or a
    bare savedata.dat (no record). Raises RemapError."""
    try:
        if zipfile.is_zipfile(src):
            with zipfile.ZipFile(src) as z:
                names = set(z.namelist())
                if BUNDLE_SAVE not in names:
                    raise RemapError("this file holds no savedata.dat")
                if z.getinfo(BUNDLE_SAVE).file_size != SAVE_SIZE:
                    raise RemapError("its savedata.dat is not %d bytes" % SAVE_SIZE)
                data = z.read(BUNDLE_SAVE)
                nums = None
                if BUNDLE_NUMBERS in names:
                    if z.getinfo(BUNDLE_NUMBERS).file_size > 8 << 20:
                        raise RemapError("its numbers.json is too big")
                    try:
                        d = json.loads(z.read(BUNDLE_NUMBERS).decode("utf-8"))
                    except (ValueError, UnicodeDecodeError):
                        raise RemapError("its numbers.json is damaged") from None
                    nums = read_snapshot_data(d, "its numbers.json")["numbers"]
        else:
            if os.path.getsize(src) != SAVE_SIZE:
                raise RemapError("a save file is %d bytes; this one is %d" % (SAVE_SIZE, os.path.getsize(src)))
            with open(src, "rb") as f:
                data, nums = f.read(), None
    except (OSError, zipfile.BadZipFile) as e:
        raise RemapError("the save could not be read (%s)" % e) from None
    if len(data) != SAVE_SIZE:
        raise RemapError("the save is not %d bytes" % SAVE_SIZE)
    return data, nums


def import_save(src, save_path, xuid, data_dir):
    """Put another PC's save in place of this profile's (the game closed): the current one is kept in save_backups,
    and its numbers.json becomes the imported one's (a bare savedata.dat: no record), so the next start remaps it into
    this PC's numbers. Interrupted, the next start's pending check tells which one is in place.
    -> {"backup", "numbers": bool}."""
    data, nums = read_bundle(src)
    snap_path = migrate_snapshot(data_dir, xuid, save_path)
    with open(save_path, "rb") as f:
        cur = f.read()
    cur_sha = sha256(cur)
    try:
        snap = load_snapshot(snap_path)
    except RemapError:
        snap = None
    old = resolve_pending(snap, cur_sha)
    try:
        write_snapshot(snap_path, old, cur_sha,
                       pending={"to": nums, "save_sha256_before": cur_sha})
        backup = _backup(data_dir, xuid, cur, "import")
        _write_atomic(save_path, data)
        if nums is None:
            os.remove(snap_path)
        else:
            write_snapshot(snap_path, nums, sha256(data))
    except OSError as e:
        raise RemapError("the save could not be imported (%s)" % e) from None
    return {"backup": backup, "numbers": nums is not None}
