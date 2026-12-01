"""Own-sounds self-tests (FROM_SCRATCH_ENEMY_DESIGN.md "Own sounds (2026-12-01)"): sounds of their own and the game's
for enemies made from scratch, on our PowerPC interpreter. Run through `python -m hodlib.scratch.selftest` (from
tools/), or alone: `python -m hodlib.scratch.selftest_snd`."""
import json
import os
import shutil
import struct
import tempfile

from .. import library
from . import guestlib, harness, ownedit, soundlib
from .selftest_m4 import snort_own

SCRIPT = """state a:
    sound "Roar"
    sound 12
    sound "hiss"
    wait 1
"""
SHOT_SCRIPT = """state a:
    shoot "spit" speed 3
    wait 1
"""


def _tmp():
    return tempfile.mkdtemp(dir=os.path.join(library.ROOT, "work"))


def _expect(fn, words):
    try:
        fn()
    except Exception as ex:  # noqa: BLE001
        assert words in str(ex), "%r not in %r" % (words, str(ex))
        return
    raise AssertionError("no error: %s" % words)


class Game:
    """The game's sound globals soundlib reads, mapped and settable (all empty: idle loader, no banks, free jobs)."""

    def __init__(self, m):
        self.m = m
        mem = m.mem
        for a, n in ((0x82902000, 0x1000), (0x8291A000, 0x4000), (0x8291D000, 0x1000)):
            mem.map(a, n)
        mem.map(0xE0010000, 0x10000)   # (the sound-bank list's array: up where the real one lives)
        self.mgr = 0x8291D800
        mem.w32(soundlib.STAGE_MGR, self.mgr)
        self.elapsed(0.0)
        for i in range(soundlib.JOBS_N):
            mem.w32(soundlib.JOBS + i * soundlib.JOB, 0xFFFFFFFF)
        mem.w32(soundlib.SB_CAP, 64)
        mem.w32(soundlib.SB_PTR, 0xE0010000)
        mem.w32(soundlib.WB_CAP, 64)

    def elapsed(self, t):
        self.m.mem.wf32(self.mgr + soundlib.MGR_ELAPSED, t)

    def ring(self, i, typ, path=""):
        a = soundlib.RING + i * soundlib.RING_REC
        self.m.mem.w32(a, typ)
        self.m.mem.write(a + soundlib.RING_PATH, path.encode("ascii") + b"\0")

    def entry(self, j, path, handle=1):
        a = 0xE0010000 + j * soundlib.ENTRY
        self.m.mem.write(a, path.encode("ascii") + b"\0")
        self.m.mem.w32(a + soundlib.ENTRY_HANDLE, handle)


def _boot(xex):
    m = harness.Module(xex)
    g = Game(m)
    m.cpu.r[1] = harness.STACK - 0x100
    m.obj = m.cpu.call(m.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
    m.call(1)
    for s, a in harness.SERVICES.items():
        m.call(s, a)
    for s, v in zip(range(137, 146), (0.0, 80.0, 80.0, 12.0, 5.0, 6.0, 0.0, 0.0, 1.0)):
        m.call(s, fargs=(v,))
    m.call(2)
    return m, g


def _queue(m, off):
    b, e = m.u32(off + 4), m.u32(off + 8)
    return [struct.unpack(">Iff", m.mem.read(x, 12)) for x in range(b, e, 12)]


def _clear(m):
    for off in (soundlib.Q_OWN, soundlib.Q_GAME):
        m.mem.w32(m.obj + off + 8, m.u32(off + 4))


def t_sndunit():
    """own_tag, check_sounds, the own section's picks (validate / sound_spec) and aicomp's sound words."""
    from . import aicomp, ailib
    from .. import enemyai
    assert soundlib.own_tag("DLL_Gloop") == "O_Gloop" and soundlib.own_tag("DLL_AbSEL") == "O_AbSEL_"
    _expect(lambda: soundlib.own_tag("Gloop"), "bad enemy name")
    ok = soundlib.check_sounds({"tag": "O_Gloop", "count": 2, "hurt": ("own", 1), "death": ("game", 65535),
                                "shots": [("own", 0)]}, 2)
    assert ok["shots"] == [("own", 0), None]
    for bad in ({"tag": "O_Gloop", "count": 2, "hurt": ("own", 2)}, {"tag": "O_Gloop", "count": 17},
                {"tag": "O Gloop", "count": 1}, {"tag": "O_Gloop", "count": 1, "death": ("game", 65536)},
                {"tag": "O_Gloop", "count": 1, "death": ("game", True)}):
        _expect(lambda: soundlib.check_sounds(bad, 0), "bad sound")
    _expect(lambda: soundlib.check_sounds({"tag": "O_Gloop", "count": 0, "shots": [None]}, 0), "a shot it does not have")
    tmp = _tmp()
    try:
        own = snort_own(tmp)
        own["sound_on"] = {"hurt": "roar", "death": 77}
        v = ownedit.validate(own)
        assert v["sound_on"] == {"hurt": "roar", "death": 77}
        for bad, words in (({"hurt": "x" * 30}, "sound name or a game sound number"), ({"bite": 1}, "damaged"),
                           ({"death": -1}, "game sound number"), ({"death": True}, "game sound number")):
            o2 = dict(own, sound_on=bad)
            _expect(lambda: ownedit.validate(o2), words)
        assert "sound_on" not in ownedit.validate(dict(own, sound_on={})), "an empty pick list is not written"
        assert "sound_on" not in ownedit.validate(dict(own, sound_on={"hurt": None}))
        s = ownedit.sound_spec(v, ["Roar", "Hiss"])
        assert s["hurt"] == ("own", 0) and s["death"] == ("game", 77) and s["count"] == 2 and s["tag"] == "O_" + v["name"][4:]
        _expect(lambda: ownedit.sound_spec(v, ["Hiss"]), 'its hurt sound "roar" is not one of its sounds ("Hiss")')
        _expect(lambda: ownedit.sound_spec(v, []), "(it has none yet)")
        assert ownedit.sound_spec(ownedit.validate(snort_own(tmp)), []) is None, "no sounds, no picks: no sound code"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ai = {"mode": "replace", "level": "script", "script": SCRIPT}
    prog = aicomp.compile(ai, sounds=["Roar", "Hiss"])
    assert prog.own_sounds and prog.game_sounds and not prog.shoots
    assert prog.area == ailib.area_size(prog.nvars, prog.neverys) + ailib.SOUND_AREA
    _expect(lambda: aicomp.compile(ai), 'no sounds of its own')
    p2 = aicomp.compile(dict(ai, script="state a:\n    sound 3\n    wait 1\n"))
    assert p2.game_sounds and not p2.own_sounds
    for word in ("velocity 1, 2", "teleport 3, 4"):   # (the other format-2 words stay refused)
        _expect(lambda: aicomp.compile(dict(ai, script="state a:\n    %s\n    wait 1\n" % word)), "can't use the newer")
    assert "sound" not in aicomp.NO_FORMAT2.split(";")[0]
    # the AI check (what the Enemy Maker runs) refuses the same words, with the build's message
    for word in ("velocity 1, 2", "teleport 3, 4", "x = vx", "x = sin(1)"):
        sc = "state a:\n    %s\n    wait 1\n" % word
        _expect(lambda: aicomp.check_ai(dict(ai, script=sc), None, ["Roar", "Hiss"]), "can't use the newer")
        _expect(lambda: aicomp.compile(dict(ai, script=sc)), "can't use the newer")
    aicomp.check_ai(dict(ai, script="state a:\n    sound 3\n    sound \"Roar\"\n    wait 1\n"), None, ["Roar"])
    del enemyai
    return ["tags, picks and aicomp's sound words"]


def _xex(tmp, own_extra=None, script=SCRIPT, sounds=("Roar", "Hiss"), shots=False):
    own = snort_own(tmp)
    own.update(own_extra or {})
    if shots:
        from . import m3
        own["shots"] = [{"name": "spit", "anim": 1, "at": [10, -12], "life": 2.0, "sound": "Hiss"},
                        {"name": "rock", "anim": 0, "at": [0, -4], "life": 0.5, "sound": 9}]
        own["shot_base"] = "0x%08X" % (m3.IMAGE_BASE - 0x100000)
    ai = {"mode": "replace", "level": "script", "script": script}
    return ownedit.build_xex(own, ai, assets=tmp, sounds=list(sounds))


def t_sndxex():
    """The XEX: s103 (once a stage, deduped, room), the script's sounds (cues, game ids, caps), hurt (s31), death (s32),
    shot sounds; an enemy without sounds builds the same XEX as before."""
    from . import ailib
    tmp = _tmp()
    out = []
    try:
        xex, info, p = _xex(tmp, {"sound_on": {"hurt": "roar", "death": 40}})
        fn = {n: a for n, a, _ in info["funcs"]}
        tag = p["spec"].sounds["tag"]
        m, g = _boot(xex)
        bank = "VX_ENEMY_" + tag
        sfx = "_ENEMY_%s.xsb" % tag

        def s103():
            m.cpu.r[1] = harness.STACK - 0x100
            r = m.call(103) & 0xFFFFFFFF
            return m.mem.cstr(r) if r else None
        assert s103() == bank, "the first copy asks for its bank"
        assert s103() is None, "once a stage"
        g.elapsed(5.0)
        m.call(5)                        # (s5 keeps the stage's largest elapsed time)
        g.elapsed(0.0)
        assert s103() == bank, "a new stage at the same manager (smaller elapsed time)"
        g.m.mem.w32(soundlib.STAGE_MGR, g.mgr + 0x10)
        g.mgr += 0x10
        g.elapsed(0.0)
        g.ring(3, 1, "DLC02:\\data\\sound\\VXJ_ENEMY_%s.xsb" % tag)
        assert s103() is None, "queued (Japanese voices, another package)"
        g.ring(3, 0)
        g.mgr += 0x10
        m.mem.w32(soundlib.STAGE_MGR, g.mgr)
        g.entry(5, "DLC01:\\data\\sound\\VX_ENEMY_%s.xsb" % tag)
        assert s103() is None, "loaded"
        g.mgr += 0x10
        m.mem.w32(soundlib.STAGE_MGR, g.mgr)
        g.entry(5, "DLC01:\\data\\sound\\VX_ENEMY_%s.xsb" % tag, handle=0)
        g.entry(6, "DLC01:\\data\\sound\\VX_ENEMY_%sX.xsb" % tag)
        g.ring(4, 1, "DLC01:\\data\\sound\\VX_ENEMY_%s.xwb" % tag)
        assert s103() == bank, "a free entry, another tag, its .xwb only: not ours"
        g.mgr += 0x10
        m.mem.w32(soundlib.STAGE_MGR, g.mgr)
        g.entry(5, "DLC01:\\data\\sound\\VX_ENEMY_%s.xsb" % tag)
        g.ring(7, 2)
        assert s103() == bank, "loaded but an unload is pending: asked again"
        g.ring(7, 0)
        g.entry(5, "x", handle=0)
        for what, setup, undo in (
                ("ring full", lambda: m.mem.w32(soundlib.LIVE, 29), lambda: m.mem.w32(soundlib.LIVE, 28)),
                ("jobs", lambda: [m.mem.w32(soundlib.JOBS + i * soundlib.JOB, 0) for i in range(61)],
                 lambda: [m.mem.w32(soundlib.JOBS + i * soundlib.JOB, 0xFFFFFFFF) for i in range(61)]),
                ("sound-bank list full", lambda: m.mem.w32(soundlib.SB_COUNT, 64), lambda: m.mem.w32(soundlib.SB_COUNT, 0)),
                ("wave-bank list full", lambda: m.mem.w32(soundlib.WB_COUNT, 64), lambda: m.mem.w32(soundlib.WB_COUNT, 0))):
            g.mgr += 0x10
            m.mem.w32(soundlib.STAGE_MGR, g.mgr)
            setup()
            assert s103() is None, what
            undo()
            assert s103() == bank, "%s: asked once there is room" % what
        g.mgr += 0x10
        m.mem.w32(soundlib.STAGE_MGR, g.mgr)
        g.ring(0, 1, "a" * 300)          # (no NUL in the path buffer: not ours, read no further)
        assert s103() == bank
        g.ring(0, 0)
        assert sfx and len(bank) <= 122
        out.append("s103 once a stage (new stage by manager or elapsed), queued/loaded/unloading, room checks")
        # the script's sounds: own cues on +252, game ids on +236, at its position, 2 a frame
        m.mem.wf32(m.obj + 164, 300.5)
        m.mem.wf32(m.obj + 168, -20.0)
        _clear(m)

        def call(name, v, frame):
            m.mem.w32(m.obj + ailib.AI_FRAME, frame)
            m.cpu.r[1] = harness.STACK - 0x100
            m.cpu.call(fn[name], m.obj, fargs=(v,))
        call("ai_osound", 1.0, 10)
        call("ai_gsound", 12.0, 10)
        call("ai_osound", 0.0, 10)       # (a third this frame: dropped)
        own_q, game_q = _queue(m, soundlib.Q_OWN), _queue(m, soundlib.Q_GAME)
        assert [m.mem.cstr(r[0]) for r in own_q] == ["VX_%s_S01" % tag] and own_q[0][1:] == (300.5, -20.0), own_q
        assert game_q == [(12, 300.5, -20.0)], game_q
        _clear(m)
        for k, v in enumerate((2.0, -1.0, float("nan"), float("inf"), 1.9)):   # (count 2: 2, -1, nan, inf out; 1.9 -> 1)
            call("ai_osound", v, 100 + 61 * k)
        assert [m.mem.cstr(r[0]) for r in _queue(m, soundlib.Q_OWN)] == ["VX_%s_S01" % tag]
        _clear(m)
        for k, v in enumerate((65535.0, 65536.0, 1e30, -0.5, 0.0)):
            call("ai_gsound", v, 1000 + 61 * k)
        assert [r[0] for r in _queue(m, soundlib.Q_GAME)] == [65535, 0]
        _clear(m)
        for f in range(20):              # (8 in 60 frames)
            call("ai_gsound", 1.0, 5000 + f)
        assert len(_queue(m, soundlib.Q_GAME)) == 8
        _clear(m)
        call("ai_gsound", 1.0, 5000 + 59)
        assert not _queue(m, soundlib.Q_GAME), "the 9th within 60 frames"
        call("ai_gsound", 1.0, 5000 + 70)
        assert len(_queue(m, soundlib.Q_GAME)) == 1
        _clear(m)
        for k in range(12):              # (the queue holds 8: the exe drains it each frame)
            call("ai_gsound", 1.0, 9000 + 100 * k)
        assert len(_queue(m, soundlib.Q_GAME)) == soundlib.MAX_QUEUED
        _clear(m)
        out.append("script sounds: cues and ids at its position, range checks, 2 a frame / 8 in 60 frames, 8 queued")
        # hurt (s31) while alive; death (s32)
        m.mem.wf32(m.obj + soundlib.HP, 30.0)
        m.cpu.r[1] = harness.STACK - 0x100
        m.call(31)
        assert [m.mem.cstr(r[0]) for r in _queue(m, soundlib.Q_OWN)] == ["VX_%s_S00" % tag]
        _clear(m)
        m.mem.wf32(m.obj + soundlib.HP, 0.0)
        m.call(31)
        assert not _queue(m, soundlib.Q_OWN), "no hurt sound for the killing hit"
        m.call(32)
        assert _queue(m, soundlib.Q_GAME) == [(40, 300.5, -20.0)], "death sound"
        out.append("hurt while alive, death")
        # shot sounds
        xex2, info2, p2 = _xex(tmp, script=SHOT_SCRIPT, shots=True)
        fn2 = {n: a for n, a, _ in info2["funcs"]}
        m2, _ = _boot(xex2)
        m2.mem.w32(m2.obj + guestlib.SHOT_VEC + 8, m2.u32(guestlib.SHOT_VEC + 4))
        for k, idx in enumerate((0, 1)):
            m2.mem.w32(m2.obj + ailib.AI_FRAME, 100 + 70 * k)
            m2.cpu.r[1] = harness.STACK - 0x100
            m2.cpu.call(fn2["ai_shoot"], m2.obj, idx, fargs=(1.0, 0.0))
        assert [m2.mem.cstr(r[0]) for r in _queue(m2, soundlib.Q_OWN)] == ["VX_%s_S01" % tag]
        assert [r[0] for r in _queue(m2, soundlib.Q_GAME)] == [9]
        assert "s103" in fn2 and "ai_gsound" not in fn2, "no script sounds: no ai_gsound"
        m2.call(10)                      # (Release frees every block, the queues' too)
        out.append("shot sounds")
        # without sounds: the XEX is as before (no soundlib code), and a game-only pick needs no bank
        own0 = snort_own(tmp)
        ai0 = {"mode": "replace", "level": "script", "script": "state a:\n    wait 1\n"}
        x0, i0, _ = ownedit.build_xex(json.loads(json.dumps(own0)), ai0, assets=tmp)
        x1, i1, _ = ownedit.build_xex(json.loads(json.dumps(own0)), ai0, assets=tmp, sounds=[])
        assert x0 == x1 and not any(n.startswith("snd_") for n, _, _ in i0["funcs"])
        xg, ig, pg = ownedit.build_xex(dict(own0, sound_on={"death": 5}), ai0, assets=tmp)
        names = {n for n, _, _ in ig["funcs"]}
        assert "snd_game" in names and "snd_own" not in names and "snd_s103" not in names and pg["spec"].sounds["count"] == 0
        out.append("no sounds: same XEX; game sounds only: no bank")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def t_sndlife():
    """harness.run (a placed enemy's whole life, the exe's drains and Release) on an enemy with sounds."""
    tmp = _tmp()
    try:
        xex, info, p = _xex(tmp, {"sound_on": {"hurt": "roar", "death": 40}})
        orig = harness.Module.__init__

        def init(self, x):
            orig(self, x)
            Game(self)
        harness.Module.__init__ = init
        try:
            from . import m2world
            sp = p["spec"]
            rep = harness.run(xex, {"name": sp.name, "resources": sp.resources, "parts": sp.parts, "body": sp.body,
                              "hide_on_death": True, "attack_flags": 0, "gravity": True, "box": sp.box,
                              "sound_bank": "VX_ENEMY_" + sp.sounds["tag"]}, services=m2world.no_stage_services())
            tag = sp.sounds["tag"]
            heard = rep["sounds"]
            assert heard == [(94, "VX_%s_S00" % tag), (95, 12)], heard   # (the third that frame: over the cap)
        finally:
            harness.Module.__init__ = orig
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return ["a placed enemy's life with sounds"]


def _wav(path, seconds=0.2):
    import math
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 10))) for i in range(int(22050 * seconds))))


def t_sndpackage():
    """A library enemy made from scratch with sounds: saved, to_level, built (own.json names them, the build state
    follows renames), staged (a level with other names refused) and installed (its bank in data/sound)."""
    from . import ownkind
    from .. import customenemies as ce, enemylib, enemysounds
    from .selftest_m4 import _fake_modules
    eid = "zmsnd"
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
        own["sound_on"] = {"hurt": "Roar", "death": 40}
        for f in ("snd_a.wav", "snd_b.wav"):
            _wav(os.path.join(assets, f))
        e = {"id": eid, "version": 0, "kind": "own", "base": "own", "name": "Roarer", "desc": "A test roarer.",
             "bestiary": True, "hp": 40, "attack": 14, "defense": 0, "defense2": 0, "points": 200, "common": 0,
             "common_chance": 0, "rare": 0, "rare_chance": 0, "soul": 0, "soul_chance": 0, "resist": [0] * 11,
             "ai": {"mode": "replace", "level": "script", "script": SCRIPT.replace('"hiss"', '"Hiss"')}, "own": own,
             "sounds": [{"name": "Roar", "file": "snd_a.wav"}, {"name": "Hiss", "file": "snd_b.wav"}]}
        e = enemylib.save(e)
        assert [s["name"] for s in e["sounds"]] == ["Roar", "Hiss"] and not e.get("ai_error"), e.get("ai_error")
        e_bad = enemylib.save(dict(json.loads(json.dumps(e)), sounds=[{"name": "Roar", "file": "snd_a.wav"}]))
        assert "Hiss" in (e_bad.get("ai_error") or ""), "a script naming a sound it lost: kept as a draft with its error"
        entry, _ = enemylib.to_level(e)
        assert [s["name"] for s in entry["sounds"]] == ["Roar", "Hiss"]
        ce.check_project({"custom_enemies": [dict(entry, id="c1")]})
        ownedit.build(e, profiles=(), assets=assets, log=lambda m: None)
        info = ownkind.read_store(os.path.join(store, name, "own"))
        assert info["sounds"] == ["Roar", "Hiss"]
        st = ownedit.build_state(e, assets=assets)
        assert not st.get("why"), st
        e2 = dict(json.loads(json.dumps(e)), sounds=[{"name": "Roar2", "file": "snd_a.wav"}, e["sounds"][1]])
        e2["own"]["sound_on"]["hurt"] = "Roar2"
        e2["ai"]["script"] = e2["ai"]["script"].replace('"Roar"', '"Roar2"')
        w2 = ownedit.build_state(e2, assets=assets).get("why") or ""
        assert "changed since" in w2, ("a renamed sound: stale", w2)
        out.append("saved, to_level, built (own.json names its sounds; a rename makes it stale)")
        _fake_modules(name, ib, info["sha256"][name + ".xex"], store)
        dst = os.path.join(tmp, "pkg")
        os.makedirs(os.path.join(dst, *ce.SOUNDS_DIR.split("/")))
        packed = []
        for i, s in enumerate(e["sounds"]):   # (as write_recipe packs them)
            f = "ce_%s_%02d.wav" % (eid, i)
            shutil.copyfile(os.path.join(assets, s["file"]), os.path.join(dst, *ce.SOUNDS_DIR.split("/"), f))
            packed.append({"name": s["name"], "file": f})
        le = dict(e, own=dict(e["own"], image_base=ib), sounds=packed)
        try:
            ownkind.stage(dst, dict(le, sounds=packed[:1]))
            raise AssertionError("a level with other sounds than its build was staged")
        except ce.CustomEnemyError as ex:
            assert "its sounds differ" in str(ex), str(ex)
        ownkind.stage(dst, le)
        r, o = ownkind.finalize_one(dst, 19, 0, le, {}, os.path.join(tmp, "nomarket"))
        tag = soundlib.own_tag(name)
        got = sorted(os.listdir(os.path.join(dst, "data", "sound")))
        assert got == sorted(["VX_ENEMY_%s.xsb" % tag, "VX_ENEMY_%s.xwb" % tag, "VXJ_ENEMY_%s.xsb" % tag,
                              "VXJ_ENEMY_%s.xwb" % tag]), got
        want = enemysounds.bank_from_assets(tag, packed, os.path.join(dst, *ce.SOUNDS_DIR.split("/")))
        for fn, blob in want.items():
            assert open(os.path.join(dst, "data", "sound", fn), "rb").read() == blob, fn
        assert b"VX_%s_S01" % tag.encode() in want["VX_ENEMY_%s.xsb" % tag]
        out.append("staged (other sounds refused), installed: %s" % ", ".join(got))
    finally:
        enemylib.LIB, enemylib.ASSETS = old_lib, old_assets
        shutil.rmtree(os.path.join(store, name), ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return out


TESTS = ["sndunit", "sndxex", "sndlife", "sndpackage"]

if __name__ == "__main__":
    for t in TESTS:
        print(t, globals()["t_" + t]())
