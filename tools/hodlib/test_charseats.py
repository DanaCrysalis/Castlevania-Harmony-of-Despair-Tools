"""Offline test of the character seat registry (hodlib/charseats.py, docs/research/CHARACTER_SLOTS_DESIGN.md §3, piece
S1): the seats and pins, the per-start rule (pins, UUID order, preferred seats, a mod refused whole when no seat is
left, the same seats for the same set in any order), refusals, the {"character": uuid, "as": ...} reference (this
start's numbers and the ones a mod was made with) and identity.json numbers.character.

  .venv/Scripts/python.exe -I tools/hodlib/test_charseats.py
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import charseats as cs, identity as idn  # noqa: E402

FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, needle=None):
    try:
        fn()
    except (cs.SeatError, idn.IdentityError) as e:
        check(needle is None or needle in str(e), "%s (%s)" % (what, e))
        return
    check(False, what + " (did not raise)")


NATHAN_MOD = "bdfa65ec-5776-56e0-aff3-5faf57048e5b"
# (character uuids chosen so their UUID order is A < B < C < D < E)
A = "10000000-0000-4000-8000-000000000001"
B = "20000000-0000-4000-8000-000000000002"
C = "30000000-0000-4000-8000-000000000003"
D = "40000000-0000-4000-8000-000000000004"
E = "50000000-0000-4000-8000-000000000005"
M1, M2, M3, M4, M5 = ("a%07d-0000-4000-8000-00000000000%d" % (i, i) for i in range(1, 6))


def ch(u, name, seat=None, pin=None):
    return {"uuid": u, "name": name, "seat": seat, "pin": pin}


NATHAN = (NATHAN_MOD, "nathan", [ch(cs.NATHAN, "Nathan", 12, 12)])

# ------------------------------------------------------------------ constants
check(cs.SEATS == (12, 13, 14, 15) and 16 not in cs.SEATS, "seats are 12-15; 16 is Axe Armor's")
check(cs.BASES == {12: 0x836C0000, 13: 0x85700000, 14: 0x85900000, 15: 0x85B00000}, "image bases per seat (§4)")
check(cs.BASES[15] + cs.SLOT_SIZE == 0x85D00000, "the pool ends at 0x85D00000")
check(cs.PINS == {"6e55c659-a89a-5382-a312-6a40a141cc7b": 12}, "Nathan's character pinned to 12 (fixed value)")
check(idn.migrate_character(NATHAN_MOD, "nathan") == cs.NATHAN, "Nathan's character uuid = v5(his mod, character/nathan)")
check(cs.free_seats() == [13, 14, 15], "free seats 13-15 while the pin holds")

# ------------------------------------------------------------------ parse_block
got = cs.parse_block([{"uuid": A.upper(), "name": " Julius ", "seat": 14, "package": "x"}])
check(got == [ch(A, "Julius", 14)], "an entry parses (uuid canonical, name trimmed, other keys left to the caller)")
check(cs.parse_block([{"uuid": cs.NATHAN, "name": "Nathan", "seat": 12, "pin": 12}], builtin=True)[0]["pin"] == 12,
      "a built-in entry may carry its pin")
raises(lambda: cs.parse_block([{"uuid": cs.NATHAN, "pin": 12}]), "pin refused outside built-ins", "built-in")
raises(lambda: cs.parse_block([{"uuid": A, "pin": 12}], builtin=True), "a pin PINS doesn't give is refused", "not this")
raises(lambda: cs.parse_block([{"uuid": cs.NATHAN, "pin": 13}], builtin=True), "a wrong pin is refused", "not this")
raises(lambda: cs.parse_block([{"name": "x"}]), "an entry without a uuid", "no uuid")
raises(lambda: cs.parse_block([{"uuid": "julius"}]), "a name is not a uuid", "not a UUID")
raises(lambda: cs.parse_block([{"uuid": A, "seat": 16}]), "seat 16 refused", "Axe Armor")
raises(lambda: cs.parse_block([{"uuid": A, "seat": 11}]), "seat 11 refused", "12-15")
raises(lambda: cs.parse_block([{"uuid": A, "seat": True}]), "seat True refused", "12-15")
raises(lambda: cs.parse_block([{"uuid": A}, {"uuid": A.upper()}]), "one uuid twice in a mod", "one uuid")
raises(lambda: cs.parse_block([{"uuid": u} for u in (A, B, C, D, E)]), "more than four characters", "at most 4")
raises(lambda: cs.parse_block([]), "an empty block", "list")
raises(lambda: cs.parse_block(["x"]), "an entry that isn't an object", "object")
raises(lambda: cs.parse_block([{"uuid": A, "name": 5}]), "a name that isn't text", "name")

# ------------------------------------------------------------------ the rule
s = cs.assign([NATHAN, (M1, "julius", [ch(A, "Julius")])])
check(s.numbers() == {cs.NATHAN: 12, A: 13}, "Nathan 12, the next character the lowest free seat")
check(not s.errors and s.owner[A] == M1 and s.holder(13) == A, "owner and holder")

s = cs.assign([(M1, "julius", [ch(A, "Julius")])])
check(s.numbers() == {A: 13}, "Nathan off: his seat 12 stays kept for him")
s = cs.assign([(M1, "julius", [ch(A, "Julius", 12)])])
check(s.at[A] == 13 and "kept for Nathan" in s.notes[M1][0], "preferred 12 is not given while pinned (%s)" % s.notes)

s = cs.assign([(M1, "m1", [ch(A, "Ann", 15)]), (M2, "m2", [ch(B, "Bob", 15)])])
check(s.numbers() == {A: 15, B: 13}, "UUID order decides who gets a contested preferred seat")
check("held by Ann" in s.notes[M2][0], "the note names the holder (%s)" % s.notes.get(M2))

# the same set in any mod order, on any PC: the same seats
w = [NATHAN, (M1, "m1", [ch(D, "Dan", 13)]), (M2, "m2", [ch(B, "Bob")]), (M3, "m3", [ch(C, "Cid", 14)])]
first = cs.assign(w).numbers()
check(all(cs.assign(list(p)).numbers() == first for p in (w[::-1], [w[2], w[0], w[3], w[1]])),
      "deterministic from the set: %s" % first)
check(first == {cs.NATHAN: 12, B: 13, C: 14, D: 15}, "in UUID order: B (no preference) takes the lowest free, C its "
      "preferred 14, D's preferred 13 is held so it takes 15 (%s)" % first)

# full: the character last in UUID order (and its whole mod) is refused, the others keep their seats
w = [NATHAN] + [(m, m[:2], [ch(u, n)]) for m, u, n in ((M1, A, "Ann"), (M2, B, "Bob"), (M3, C, "Cid"), (M4, D, "Dan"))]
s = cs.assign(w)
check(s.numbers() == {cs.NATHAN: 12, A: 13, B: 14, C: 15} and list(s.errors) == [M4], "fifth character refused")
check("13-15" in s.errors[M4] and "Nathan, Ann, Bob, Cid" in s.errors[M4] and "turn one off" in s.errors[M4],
      "the refusal names the seats and holders (%s)" % s.errors[M4])
check(D not in s.at and D not in s.characters, "a refused character has no seat")

# a mod is seated whole or not at all; mods go in the order of their first character's UUID
w = [NATHAN, (M1, "m1", [ch(A, "Ann"), ch(E, "Eve")]), (M2, "m2", [ch(B, "Bob")]), (M3, "m3", [ch(C, "Cid")])]
s = cs.assign(w)
check(list(s.errors) == [M3] and s.numbers() == {cs.NATHAN: 12, A: 13, B: 14, E: 15},
      "m1 (first character A) seated whole, m3 left out (%s %s)" % (s.numbers(), s.errors))

# a mod that doesn't fit doesn't stop a later one that does (a1=A, c1=B, c2=C, b1=D, a2=E)
w = [NATHAN, (M1, "ma", [ch(A, "a1"), ch(E, "a2")]), (M2, "mb", [ch(D, "b1")]), (M3, "mc", [ch(B, "c1"), ch(C, "c2")])]
s = cs.assign(w)
check(list(s.errors) == [M3] and s.numbers() == {cs.NATHAN: 12, A: 13, D: 14, E: 15},
      "mc refused, mb still fits after it (%s %s)" % (s.numbers(), s.errors))
check("Nathan, a1, b1, a2" in s.errors[M3], "the refusal names the final holders (%s)" % s.errors[M3])
check(all(cs.assign(p).numbers() == s.numbers() and set(cs.assign(p).errors) == {M3}
          for p in ([w[3], w[1], w[0], w[2]], w[::-1])), "the same in any mod order")

# one character in two mods (a copy): neither is on
s = cs.assign([(M1, "one", [ch(A, "Ann")]), (M2, "two", [ch(A, "Ann")]), (M3, "m3", [ch(B, "Bob")])])
check(set(s.errors) == {M1, M2} and s.numbers() == {B: 13} and "two" in s.errors[M1] and "one" in s.errors[M2],
      "one character in two mods: both refused, naming each other (%s)" % s.errors)

# a third-party copy of the pinned uuid, a pin claimed without parse_block's say-so
s = cs.assign([(M1, "fake", [ch(cs.NATHAN, "Nathan?")])])
check(M1 in s.errors and "built-in" in s.errors[M1] and not s.at, "a non-built-in entry with Nathan's uuid refused")
s = cs.assign([(M1, "fake", [ch(A, "Ann", pin=12)])])
check(M1 in s.errors and "pin" in s.errors[M1], "a pin PINS doesn't give is refused in assign too")
s = cs.assign([(M1, "self", [ch(M1, "Me")])])
check(M1 in s.errors, "a character with its mod's own uuid is refused")
raises(lambda: cs.assign([(M1, "a", []), (M1.upper(), "b", [])]), "one mod given twice")

# the catalog: a uuid known as another kind
cat = idn.Catalog()
cat.see(B, "item", "Refectio")
s = cs.assign([(M1, "m1", [ch(A, "Ann")]), (M2, "m2", [ch(B, "Bob")])], known=cat)
check(list(s.errors) == [M2] and "item" in s.errors[M2] and s.numbers() == {A: 13}, "uuid copied from an item refused")

# moved()
s = cs.assign([NATHAN, (M1, "m1", [ch(B, "Bob")])])
check(cs.moved({cs.NATHAN: 12, B: 14, A: 13}, s) == [(B, 14, 13)], "moved lists seat changes only")

# ------------------------------------------------------------------ references
s = cs.assign([NATHAN, (M1, "m1", [ch(A, "Ann", 14)]), (M2, "m2", [ch(B, "Bob", 14)])])
own = [ch(B, "Bob", 14)]
v = {"params": [{"character": B, "as": "id"}, {"character": B, "as": "bit"}, {"character": B, "as": "index"},
                {"character": B, "as": "base", "plus": 0x28E8}, {"character": B}],
     "item": {"item": A, "as": "index"},
     "nathan": {"character": cs.NATHAN, "as": "bit", "name": "Nathan"},
     "other": {"character": A, "name": "Ann", "tested": 15, "as": "index"}}
r = s.resolve(v, M2, own, "feature x settings")
check(r["params"] == [13, 1 << 12, 12, 0x85700000 + 0x28E8, 13], "this start's id/bit/index/base(+plus) (%s)" % r)
check(r["item"] == {"item": A, "as": "index"}, "item references are left for itemslots")
check(r["nathan"] == 0x800 and r["other"] == 13, "another mod's character: its seat now (tested ignored)")
check(s.info(A) =={"uuid": A, "seat": 14, "id": 14, "bit": 0x2000, "index": 13,
                                               "base": 0x85900000}, "info")
p = cs.probe(v, own, "feature x settings")
check(p["params"] == [14, 1 << 13, 13, 0x85900000 + 0x28E8, 14] and p["nathan"] == 0x800 and p["other"] == 14,
      "probe: the numbers the mod was made with (own preferred, Nathan's pin, tested) (%s)" % p)
check(cs.probe({"character": C}, [ch(C, "Cid")], "x") == 13, "probe: own without a preferred seat -> first free")
check(cs.ref_uuids(v, own, "x") == [B, B, B, B, B, cs.NATHAN, A], "ref_uuids")
check(cs.has_refs(v) and not cs.has_refs({"item": A}) and not cs.is_ref({"character": A, "item": A}),
      "has_refs / is_ref (an item reference is not a character one)")
s2 = cs.assign([(M2, "m2", own)])
raises(lambda: s2.resolve({"character": A, "tested": 13}, M2, own, "x"), "a character that is off", "is off")
s3 = cs.assign([(M1, "m1", [ch(A, "a")]), (M2, "m2", [ch(B, "b")]), (M3, "m3", [ch(C, "c")]), (M4, "m4", [ch(D, "d")])])
raises(lambda: s3.resolve({"character": D}, M4, [ch(D, "d")], "x"), "own character without a seat", "can't be on")
raises(lambda: cs.probe({"character": A}, own, "x"), "another mod's character needs tested", "tested")
raises(lambda: cs.probe({"character": B, "tested": 13}, own, "x"), "own character with tested", "own character")
raises(lambda: cs.probe({"character": "julius", "tested": 13}, own, "x"), "a name is not a reference", "display")
raises(lambda: cs.probe({"character": A, "tested": 16}, own, "x"), "tested 16", "tested")
raises(lambda: cs.probe({"character": B, "as": "number"}, own, "x"), "unknown as", "as is")
raises(lambda: cs.probe({"character": B, "plus": 4}, own, "x"), "plus without base", "plus")
raises(lambda: cs.probe({"character": B, "as": "base", "plus": 0x200000}, own, "x"), "plus beyond the slot", "plus")
raises(lambda: cs.probe({"character": cs.NATHAN, "tested": 13}, own, "x"), "Nathan tested off his pin", "pinned")
raises(lambda: cs.value(16), "value(16)", "seat")
two = [ch(A, "a"), ch(B, "b")]
check(cs.probe([{"character": A}, {"character": B}], two, "x") == [13, 14], "probe seats a mod's own characters together")
two = [ch(A, "a", 14), ch(B, "b", 14)]
check(cs.probe([{"character": A}, {"character": B}], two, "x") ==
      [cs.assign([(M1, "m", two)]).at[u] for u in (A, B)] == [14, 13], "probe matches a start with that mod alone")
check(cs.assign([(M1, "m", [ch(cs.NATHAN.upper(), "N")])]).errors.get(M1), "assign parses character uuids (pin check)")
raises(lambda: cs.value(13, "number"), "value with an unknown as", "as is")
raises(lambda: cs.probe({"character": B, "As": "bit"}, own, "x"), "a mistyped key is refused, not passed over", "'As'")
check(cs.probe({"character": C}, [ch(C, "Cid", 12)], "x") == 13, "probe: own preferring the pinned 12 -> 13, as a start")

# ------------------------------------------------------------------ identity.json numbers.character
tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "identity.json")
    idn.Catalog.update(path, lambda c: c.other.__setitem__("numbers", {"package": {M5: 40}, "character": {E: 15}}))
    s = cs.assign([NATHAN, (M1, "m1", [ch(A, "Ann")])])
    cs.record(path, s)
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    check(d["numbers"] == {"package": {M5: 40}, "character": {cs.NATHAN: 12, A: 13}},
          "numbers.character = this start's seats (old entries gone), other kinds kept (%s)" % d["numbers"])
    c = idn.Catalog.load(path)
    check(c.kind(A) == "character" and c.owner(A) == M1 and c.name(A) == "Ann" and c.owner(cs.NATHAN) == NATHAN_MOD,
          "seated characters seen in the catalog with their mod as owner")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(FAILS) if FAILS else "\nall ok")
sys.exit(1 if FAILS else 0)
