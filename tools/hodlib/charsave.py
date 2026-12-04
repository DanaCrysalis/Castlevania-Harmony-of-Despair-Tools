"""The character save move (docs/research/CHARACTER_SLOTS_DESIGN.md §5, piece S6).

A new character plays at a seat, game id 12-15, handed out per start by character UUID (charseats.py). The save
(savedata.dat) keeps 290 bytes per id ("rows", below). When a seat's holder changes between the save's record and
this start, the rows move, offline, at the start (the game closed), in the same write as C2's item remap
(saveremap.remap_profile's hooks: items first, then the rows; one backup):

  1. the old holder's rows go to its mod's save folder, <content root>\\hodmods\\<mod uuid32>-SAVES\\<XUID>\\
     character_rows.bin (one entry per character UUID, with the item numbers the save had: rows A and F hold item
     numbers);
  2. the new holder's stored rows come back, rows A and F remapped from the item numbers stored with them to this
     start's; an item that is gone becomes an empty slot / mastery 0; no stored rows: zeros (the game then gives the
     character its default equipment, flag 0x2628);
  3. 0x32C8 (the selected id) on that seat goes to 1 (Soma).

Who holds a seat comes only from that save's own record (numbers.json "character": {uuid: seat}, written by the C2
code after the save's write). A save whose record has no "character" kind (a record from before S6) is read from its
contents: seat 12 with any non-zero byte is the compiled Nathan's (he was pinned to 12 up to 0.7.1, and only he could
play there then). A save with no record at all (never started by a loader with C2, or a record lost or damaged) has no
known holder on any seat: after 0.7.1 seat 12 is pooled like 13-15, so non-zero rows on 12-15 are parked in the
fallback file as "unclaimed" (never overwritten, never filed under a character); otherwise nobody's. Nathan is treated like any
character (CS-3): with him off, his rows sit in his mod's save folder.

character_rows.bin: b"HODCROWS", u32 format, u32 CRC-32 of the payload, u32 payload length (big-endian), then the
payload, UTF-8 JSON: {"characters": {uuid: {"rows": hex of 290 bytes, "items": {item kind: {uuid: index}} or null,
"seat", "name", "written"}}}. A damaged file refuses the start (never overwritten on a guess).
"""
import binascii
import datetime
import json
import os
import struct
import uuid

from . import charseats, identity, saveremap

SEATS = charseats.SEATS
# (save offset of id 1's field, bytes per id): SAVE_NUMBER_KEYED_FIELDS §3.2; 290 bytes per id
FIELDS = ((0x0028, 60),    # A: 15 u32 equipped item ids
          (0x2478, 4), (0x24B8, 4), (0x24F8, 4),
          (0x2538, 15),
          (0x2628, 1),     # the "equipment initialised" flag
          (0x2638, 200),   # F: 50 u32 mastery, by an item's index within its kind
          (0x32B8, 1),
          (0x32C9, 1))     # the colour
ROW_SIZE = sum(n for _o, n in FIELDS)
ROW_A, ROW_F = (0, 60), (60 + 4 + 4 + 4 + 15 + 1, 200)   # (where rows A and F sit inside the 290 bytes)
SELECTED = 0x32C8
SOMA = 1
KIND = charseats.KIND
NATHAN_MOD = "bdfa65ec-5776-56e0-aff3-5faf57048e5b"   # (make_hodmods.BUILTIN_UUIDS["nathan"]; test_charsave checks it)
ROWS_FILE = "character_rows.bin"
INVENTORY = 0x03E8                # (u8 per item: high nibble copies, low nibble flags; 0x13 = 1 copy, owned)
INVENTORY_COUNT = 8331
INITIALISED = 0x2628              # (u8 per id: 1 once the game gave the character its def's equipment)
# Start items a seat that played before them gets once (grant_hook): {character uuid: [(equipment word, item id)]}.
# The host Nathan (make_hodmods BUILTIN_UUIDS "character/nathan-host") got Card Swap (his package's utility row, weapon
# 0x96 = item 0xC9) in word 1 in nathan v9 (Dana's request 2026-12-01); a fresh seat takes it from his def.
NATHAN_HOST = "a7d99a26-f2e1-4c2b-b4da-0ab2b0cb0676"
START_GRANTS = {NATHAN_HOST: [(1, 0xC9)]}
FALLBACK = "_characters"          # <root>\hodmods\_characters\<XUID>\: rows of a character whose mod isn't known
MAGIC, FORMAT = b"HODCROWS", 1
HEAD = struct.Struct(">8sIII")
FILE_MAX = 1 << 20

assert ROW_SIZE == 290 and ROW_F[0] == 88


class CharSaveError(saveremap.RemapError):
    pass


# ------------------------------------------------------------------ the rows
def spans(cid):
    """[(save offset, length)] of character id cid's rows."""
    return [(off + n * (cid - 1), n) for off, n in FIELDS]


def read_rows(data, cid):
    return b"".join(bytes(data[o:o + n]) for o, n in spans(cid))


def write_rows(data, cid, rows):
    if len(rows) != ROW_SIZE:
        raise CharSaveError("character rows are %d bytes, not %d" % (len(rows), ROW_SIZE))
    i = 0
    for o, n in spans(cid):
        data[o:o + n] = rows[i:i + n]
        i += n


def _blank(rows, span):
    b = bytearray(rows)
    b[span[0]:span[0] + span[1]] = bytes(span[1])
    return bytes(b)


def item_numbers(numbers):
    """The item kinds of a numbering ({kind: {uuid: index}}), as stored with rows."""
    return {k: dict((numbers or {}).get(k) or {}) for k in saveremap.ITEM_KINDS if (numbers or {}).get(k)}


def remap_rows(rows, items_from, items_to, cid):
    """Rows A and F from the item numbers `items_from` (stored with the rows) to `items_to` (this start's record):
    a moved item follows its UUID; an item `items_to` doesn't have becomes 0 (empty slot, mastery 0); official and
    pinned numbers are never touched. items_from None (rows stored without their item map): A and F become zeros.
    -> (rows, [note])."""
    if items_from is None:
        return _blank(_blank(rows, ROW_A), ROW_F), ["its equipment and mastery were stored without their item "
                                                    "numbers, so they start empty"]
    fr, to = item_numbers(items_from), item_numbers(items_to)
    p = saveremap.plan(fr, to)
    fixed = saveremap.fixed_numbers()
    for kind in saveremap.ITEM_KINDS:   # (gone: an item stored with the rows that this start's record doesn't have)
        dests = set(p.moves.get(kind, {}).values())
        for u, i in (fr.get(kind) or {}).items():
            if u not in (to.get(kind) or {}) and saveremap._valid_range(kind, i) and i not in fixed.get(kind, ()) \
                    and i not in dests:
                p.clear.setdefault(kind, set()).add(i)
    if not p:
        return bytes(rows), []
    buf = bytearray(saveremap.SAVE_SIZE)
    write_rows(buf, cid, rows)
    users = saveremap.mastery_users(buf)
    users = {k: v & {cid} for k, v in users.items()}
    return read_rows(saveremap.apply(buf, p, users), cid), []


# ------------------------------------------------------------------ who holds a seat
def holders(old, data):
    """{seat: character uuid} the save holds: from its record's "character" kind; a record without it (from before
    S6): seat 12 with any non-zero byte is the compiled Nathan's (pinned there up to 0.7.1), 13-15 nobody's (§5,
    migration); no record: nobody known (the mover parks live rows as unclaimed)."""
    if old is not None and KIND in old:
        return {s: u for u, s in old[KIND].items() if s in SEATS}
    return {12: charseats.NATHAN} if old is not None and any(read_rows(data, 12)) else {}


# ------------------------------------------------------------------ the rows files
def rows_path(root, mod_uuid, xuid):
    from . import modstores
    if mod_uuid:
        return os.path.join(modstores.store_dir(root, mod_uuid, xuid), ROWS_FILE)
    return os.path.join(modstores.base(root), FALLBACK, xuid.upper(), ROWS_FILE)


def encode_file(entries):
    payload = json.dumps({"characters": entries}, indent=1, sort_keys=True).encode("utf-8")
    return HEAD.pack(MAGIC, FORMAT, binascii.crc32(payload) & 0xFFFFFFFF, len(payload)) + payload


def decode_file(raw, what=ROWS_FILE):
    """character_rows.bin's bytes -> {character uuid: entry}, each checked. Raises CharSaveError."""
    if len(raw) < HEAD.size:
        raise CharSaveError("%s is damaged (too short)" % what)
    magic, fmt, crc, n = HEAD.unpack_from(raw)
    if magic != MAGIC or fmt != FORMAT:
        raise CharSaveError("%s is not a character rows file of this version" % what)
    payload = raw[HEAD.size:]
    if len(payload) != n or binascii.crc32(payload) & 0xFFFFFFFF != crc:
        raise CharSaveError("%s is damaged (its check doesn't match)" % what)
    try:
        d = json.loads(payload.decode("utf-8"))
        chars = d["characters"]
        if not isinstance(chars, dict):
            raise ValueError
        out = {}
        for u, e in chars.items():
            if not identity.is_uuid(u) or not isinstance(e, dict):
                raise ValueError
            rows = bytes.fromhex(e["rows"])
            if len(rows) != ROW_SIZE:
                raise ValueError
            items = e.get("items")
            if items is not None:
                items = saveremap.clean_numbers(items, what)
            out[identity.parse(u)] = dict(e, rows=rows, items=items)
    except (ValueError, KeyError, TypeError, UnicodeDecodeError, saveremap.RemapError):
        raise CharSaveError("%s is damaged (its entries can't be read)" % what) from None
    return out


def load_file(path):
    """-> {character uuid: entry} ({} when there is no file). Raises CharSaveError when it can't be read."""
    try:
        if os.path.getsize(path) > FILE_MAX:
            raise CharSaveError("%s is too big" % path)
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return {}
    except OSError as e:
        raise CharSaveError("%s could not be read (%s)" % (path, e)) from None
    return decode_file(raw, path)


def write_file(path, entries):
    from . import modstores
    for d in (os.path.dirname(path), os.path.dirname(os.path.dirname(path))):
        if modstores._is_reparse(d):
            raise CharSaveError("%s is a junction or link: character rows are never kept through one" % d)
    out = {u: dict(e, rows=e["rows"].hex()) for u, e in entries.items()}
    saveremap._write_atomic(path, encode_file(out))


# ------------------------------------------------------------------ the move (a saveremap hook)
def plan_moves(before, want):
    """[(seat, old holder or None, new holder or None)] of the seats whose holder changes."""
    return [(s, before.get(s), want.get(s)) for s in SEATS if before.get(s) != want.get(s)]


def mover(root, seats_now, owner_of=None, name=None, lock=None, now=None):
    """The S6 hook for saveremap.remap_profile(hooks=[...]): fn(data, old, after, xuid, save_path) -> [note].
    root: the game's content root (where the mods' -SAVES folders are). seats_now: this start's {character uuid:
    seat} (charseats.Seats.numbers() of the mods that are on). owner_of(character uuid) -> its mod's uuid or None
    (this start's seats, then the catalog). lock: a context manager factory held while rows files are read and written
    (modstores.StoreLock). It sets after["character"] to the seats' holders after the move, so the record is updated
    only by the write that moves the rows."""
    want = {}
    for u, s in (seats_now or {}).items():
        if s not in SEATS or s in want:
            raise CharSaveError("this start's seats are damaged (%s at %r)" % (identity.short(u), s))
        want[s] = identity.parse(u)
    name = name or identity.short
    stamp = now or (lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def owner(u):
        m = owner_of(u) if owner_of else None
        if not m and u == charseats.NATHAN:
            m = NATHAN_MOD
        return identity.parse(m) if m and identity.is_uuid(m) else None

    unclaimed = {}   # (key -> seat: rows found with no record to name their holder)

    def label(u):
        return "the rows found on id %d with no record" % unclaimed[u] if u in unclaimed else name(u)

    def fn(data, old, after, xuid, save_path):
        before = holders(old, data)
        if old is None or KIND not in old:   # (no record of holders: a first S6 start, or a record lost or damaged.
            # Rows on a seat holders() names nobody for (13-15; 12 too with no record at all, pooled after 0.7.1)
            # then have no known holder; they are parked in the fallback file, never overwritten)
            for s in SEATS:
                if s not in before and any(read_rows(data, s)):
                    u = str(uuid.uuid4())
                    unclaimed[u] = s
                    before[s] = u
        after[KIND] = {u: s for s, u in sorted(want.items())}
        moves = plan_moves(before, want)
        if not moves:
            return []
        items_now = item_numbers(after)
        try:
            ctx = lock() if lock else _NoLock()
        except Exception as e:  # noqa: BLE001
            raise CharSaveError("the characters' rows could not be moved (%s)" % e) from None
        try:
            with ctx:
                return _move(data, moves, items_now, xuid, owner, label, stamp, root)
        except CharSaveError:
            raise
        except OSError as e:
            raise CharSaveError("the characters' rows could not be moved (%s): the save was not changed" % e) from None
        except Exception as e:  # noqa: BLE001  (modstores.StoreBusy / StoreError from the lock)
            raise CharSaveError("the characters' rows could not be moved (%s)" % e) from None
    return fn


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _move(data, moves, items_now, xuid, owner, name, stamp, root):
    notes = []
    files = {}   # path -> {uuid: entry}

    def entries(path):
        if path not in files:
            files[path] = load_file(path)
        return files[path]

    # 1. Every file the move reads or writes, read and checked first (a damaged one refuses before anything changes).
    outs = {}
    for seat, a, _b in moves:
        if a:
            outs[a] = (seat, read_rows(data, seat))
            entries(rows_path(root, owner(a), xuid))
    for _s, _a, b in moves:
        if b and b not in outs:
            entries(rows_path(root, owner(b), xuid))
            if owner(b):
                entries(rows_path(root, None, xuid))
    # 2. The leaving holders' rows into their files (before savedata.dat: the caller writes it after this hook).
    changed = set()
    for a, (seat, rows) in outs.items():
        p = rows_path(root, owner(a), xuid)
        entries(p)[a] = {"rows": rows, "items": items_now, "seat": seat, "name": name(a) or "", "written": stamp()}
        changed.add(p)
        if owner(a):   # (an entry kept while its mod wasn't known goes: this one is newer)
            fb = rows_path(root, None, xuid)
            if os.path.exists(fb) and a in entries(fb):
                del entries(fb)[a]
                changed.add(fb)
    for p in sorted(changed):
        write_file(p, entries(p))
    # 3. The new holders' rows in, then the selected id.
    for seat, a, b in moves:
        if b is None:
            rows = bytes(ROW_SIZE)
        elif b in outs:   # (it only changed seats: its rows are in this start's numbers already)
            rows = outs[b][1]
        else:
            e = entries(rows_path(root, owner(b), xuid)).get(b)
            if e is None and owner(b):
                e = entries(rows_path(root, None, xuid)).get(b)
            if e is None:
                rows = bytes(ROW_SIZE)
            else:
                rows, more = remap_rows(e["rows"], e.get("items"), items_now, seat)
                notes += ["%s: %s" % (name(b), t) for t in more]
        write_rows(data, seat, rows)
        if data[SELECTED] == seat:
            data[SELECTED] = SOMA
        notes.append(_note(seat, a, b, name, b is not None and rows != bytes(ROW_SIZE)))
    return notes


def _note(seat, a, b, name, restored):
    if a and b:
        return "seat %d now holds %s (%s); %s's progress is kept in its mod's save folder" % (
            seat, name(b), "progress restored" if restored else "new", name(a))
    if a:
        return "%s is off this start: its progress (id %d) is kept in its mod's save folder" % (name(a), seat)
    return "%s plays as id %d this start (%s)" % (name(b), seat, "progress restored" if restored else "new")


# ------------------------------------------------------------------ start items for seats that played before them
def grant_hook(seats_now, grants=None):
    """A saveremap hook (run after mover's): fn(data, old, after, xuid, save_path) -> [note]. For each character in
    grants (START_GRANTS) seated this start (seats_now: {character uuid: seat}) whose seat already has its equipment
    (the initialised byte is 1: a fresh seat gets the def's start items from the game), each (word, item) whose
    equipment word is 0 and whose item has no copies is granted: one copy owned (its flags kept, 0x13 set) and put in
    that word. Once owned it is never granted again (no marker: an unequipped one stays unequipped)."""
    grants = START_GRANTS if grants is None else grants
    seated = {identity.parse(u): s for u, s in (seats_now or {}).items()}

    def fn(data, old, after, xuid, save_path):
        notes = []
        for u, items in grants.items():
            seat = seated.get(identity.parse(u))
            if seat not in SEATS or data[INITIALISED + seat - 1] != 1:
                continue
            for word, item in items:
                at = FIELDS[0][0] + (seat - 1) * FIELDS[0][1] + 4 * word
                if not 0 <= item < INVENTORY_COUNT or struct.unpack_from(">I", data, at)[0] != 0 or \
                        data[INVENTORY + item] >> 4:
                    continue
                data[INVENTORY + item] = (data[INVENTORY + item] & 0x0F) | 0x13
                struct.pack_into(">I", data, at, item)
                notes.append("id %d got its start item 0x%X (equipment word %d), new since its last start" % (
                    seat, item, word))
        return notes
    return fn
