"""Boss self-tests (FROM_SCRATCH_ENEMY_DESIGN.md "Boss setting (2026-12-02)"): an enemy made from scratch that the game
takes for a boss, on our PowerPC interpreter. Run through `python -m hodlib.scratch.selftest` (from tools/), or alone:
`python -m hodlib.scratch.selftest_boss`."""
import json
import os
import shutil
import sys
import tempfile

from .. import library
from . import guestlib, harness, ownedit
from .selftest_m4 import snort_own


AI = {"mode": "replace", "level": "script", "script": "state a:\n    wait 1\n"}


def _tmp():
    return tempfile.mkdtemp(dir=os.path.join(library.ROOT, "work"))


def _expect(fn, words):
    try:
        fn()
    except Exception as ex:  # noqa: BLE001
        assert words in str(ex), "%r not in %r" % (words, str(ex))
        return
    raise AssertionError("no error: %s" % words)


def _boot(xex):
    """The module's object after export 1, the service setters, the stats push and Init (harness.run's opening)."""
    m = harness.Module(xex)
    m.cpu.r[1] = harness.STACK - 0x100
    m.obj = m.cpu.call(m.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
    m.call(1)
    for s, a in harness.SERVICES.items():
        m.call(s, a)
    for s, v in zip(range(137, 146), (0.0, 80.0, 80.0, 12.0, 5.0, 6.0, 0.0, 0.0, 1.0)):
        m.call(s, fargs=(v,))
    m.call(2)
    return m


def t_bossunit():
    """The own section's "boss" (only true is written), the spec, and an enemy without it building the XEX it had."""
    tmp = _tmp()
    try:
        own = snort_own(tmp)
        v = ownedit.validate(dict(own, boss=True))
        assert v["boss"] is True
        assert "boss" not in ownedit.validate(dict(own, boss=False)), "off is not written (older SHAs stay)"
        assert "boss" not in ownedit.validate(own)
        for bad in ("yes", 1):
            _expect(lambda: ownedit.validate(dict(own, boss=bad)), "counts as the stage's boss: on or off")
        _expect(lambda: guestlib.EnemySpec("DLL_Gloop", ["data/enemy/gloop/p_gloop.opd"], [(1, 0, 1, 0)], boss=1),
                "boss: True or False")
        x0, _, p0 = ownedit.build_xex(json.loads(json.dumps(own)), AI, assets=tmp)
        x1, _, _ = ownedit.build_xex(dict(json.loads(json.dumps(own)), boss=False), AI, assets=tmp)
        xb, ib, pb = ownedit.build_xex(dict(json.loads(json.dumps(own)), boss=True), AI, assets=tmp)
        assert p0["spec"].boss is False and pb["spec"].boss is True
        assert x0 == x1, "boss off builds the XEX it had"
        assert xb != x0
        from . import xexcheck
        assert not xexcheck.check(xb, [a for _, a, _ in ib["funcs"]])
        assert ownedit.description_sha(own, AI, assets=tmp) != ownedit.description_sha(dict(own, boss=True), AI, assets=tmp)
        assert ownedit.description_sha(ownedit.validate(own), AI, assets=tmp) ==             ownedit.description_sha(ownedit.validate(dict(own, boss=False)), AI, assets=tmp), "saved off: the SHA it had"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return ["own.boss validated, spec, XEX unchanged without it"]


def t_bossxex():
    """A boss's module: +61 = 1 and s12 = 1 from the start; s13 raises +62 once a player is in its room while it lives
    (kept after); s14 / s35 raise +63 / +65 once it is dead; a normal enemy's getters only read the bytes."""
    from . import m2world, m3
    tmp = _tmp()
    out = []
    try:
        own = snort_own(tmp)
        xb, _, pb = ownedit.build_xex(dict(json.loads(json.dumps(own)), boss=True), AI, assets=tmp)
        m = _boot(xb)
        assert m.u8(61) == 1 and m.call(12) & 0xFF == 1, "a boss from its constructor"
        m.call(42, 3)
        m.call(43, 4)
        assert m.u8(544) == 3 and m.u8(545) == 4
        assert m.call(13) & 0xFF == 0 and m.u8(62) == 0, "no player in its room: no boss start"
        assert m.call(14) & 0xFF == 0 and m.call(35) & 0xFF == 0, "alive: no defeat bytes"
        m.call(43, 3)
        assert m.call(13) & 0xFF == 1 and m.u8(62) == 1, "a player in its room: boss start"
        m.call(43, 4)
        assert m.call(13) & 0xFF == 1, "kept once raised (the stand-in latches it too)"
        assert m.call(14) & 0xFF == 0 and m.u8(63) == 0 and m.u8(65) == 0
        m.mem.w8(m.obj + 64, 1)          # (dead: the exe's +466, or the module's own kill)
        assert m.call(35) & 0xFF == 1 and m.u8(65) == 1, "dead: +65 (-> exe +467, the stage clear)"
        assert m.call(14) & 0xFF == 1 and m.u8(63) == 1, "dead: +63 (the boss music fades)"
        out.append("s12/s13/s14/s35 of a boss")
        m2 = _boot(xb)
        m2.mem.w8(m2.obj + 64, 1)
        m2.call(42, 5)
        m2.call(43, 5)
        assert m2.call(13) & 0xFF == 0 and m2.u8(62) == 0, "a dead boss never starts"
        x0, _, _ = ownedit.build_xex(json.loads(json.dumps(own)), AI, assets=tmp)
        n = _boot(x0)
        n.call(42, 2)
        n.call(43, 2)
        n.mem.w8(n.obj + 64, 1)
        assert n.u8(61) == 0 and n.call(12) & 0xFF == 0
        assert n.call(13) & 0xFF == 0 and n.call(14) & 0xFF == 0 and n.call(35) & 0xFF == 0, "a normal enemy: plain reads"
        out.append("a dead boss never starts; normal enemies unchanged")
        exp = dict(m3.expect(pb["box"]), name=own["name"], boss=True)
        exp["parts"] = pb["spec"].parts
        rep = harness.run(xb, exp, services=m2world.no_stage_services())
        out.append("harness: %d steps" % len(rep["steps"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def t_bosspackage():
    """A library boss made from scratch: saved, to_level (own.boss), built (own.json "boss", toggling it makes the
    build stale), staged (a level saying otherwise refused)."""
    from . import ownkind
    from .. import customenemies as ce, enemylib
    eid = "zmbos"
    name = enemylib.clone_name(eid)
    store = ce.module_store()
    if os.path.exists(os.path.join(store, name)):
        raise AssertionError("%s is in the module store already (a test left it?)" % name)
    tmp = _tmp()
    assets = os.path.join(tmp, "assets")
    os.makedirs(assets)
    old_lib, old_assets = enemylib.LIB, enemylib.ASSETS
    enemylib.LIB, enemylib.ASSETS = os.path.join(tmp, "lib"), assets
    out = []
    try:
        ib = enemylib.free_slot(library.CONTENT)
        own = snort_own(assets, name=name, stem=eid, image_base=ib)
        own["boss"] = True
        e = {"id": eid, "version": 0, "kind": "own", "base": "own", "name": "Big Snort", "desc": "A test boss.",
             "bestiary": True, "hp": 400, "attack": 14, "defense": 0, "defense2": 0, "points": 2000, "common": 0,
             "common_chance": 0, "rare": 0, "rare_chance": 0, "soul": 0, "soul_chance": 0, "resist": [0] * 11,
             "own": own, "ai": AI}
        e = enemylib.save(e)
        assert e["own"].get("boss") is True
        entry, _ = enemylib.to_level(e)
        assert entry["own"].get("boss") is True, entry["own"]
        ce.check_project({"custom_enemies": [dict(entry, id="c1")]})
        assert ownkind.clean("x", entry["own"]).get("boss") is True
        assert "boss" not in ownkind.clean("x", dict(entry["own"], boss=False))
        _expect(lambda: ownkind.clean("x", dict(entry["own"], boss="yes")), "damaged boss setting")
        ownedit.build(e, profiles=(), assets=assets, log=lambda m: None)
        info = ownkind.read_store(os.path.join(store, name, "own"))
        assert info.get("boss") is True
        assert not ownedit.build_state(e, assets=assets).get("why")
        e2 = json.loads(json.dumps(e))
        del e2["own"]["boss"]
        assert "changed since" in (ownedit.build_state(e2, assets=assets).get("why") or ""), "boss off: stale"
        out.append("saved, to_level, built (own.json boss; toggling it makes the build stale)")
        dst = os.path.join(tmp, "pkg")
        os.makedirs(dst)
        le = dict(e, own=dict(e["own"], image_base=ib))
        le_off = dict(le, own={k: v for k, v in le["own"].items() if k != "boss"})
        try:
            ownkind.stage(dst, le_off)
            raise AssertionError("a level saying not-a-boss was staged with a boss build")
        except ce.CustomEnemyError as ex:
            assert "its boss setting differs" in str(ex), str(ex)
        out.append("staging refuses a level whose boss setting differs from the build")
    finally:
        enemylib.LIB, enemylib.ASSETS = old_lib, old_assets
        shutil.rmtree(os.path.join(store, name), ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return out


TESTS = ["bossunit", "bossxex", "bosspackage"]


def main(argv):
    fails = 0
    for n in argv or TESTS:
        try:
            print("PASS %s  %s" % (n, globals()["t_" + n]()))
        except Exception as ex:  # noqa: BLE001
            import traceback
            fails += 1
            print("FAIL %s  %s" % (n, ex))
            traceback.print_exc()
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
