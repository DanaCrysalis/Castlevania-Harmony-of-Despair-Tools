"""Own sounds for enemies made from scratch, as PowerPC guest code (FROM_SCRATCH_ENEMY_DESIGN.md "Own sounds
(2026-12-01)"). Nothing of the proxy: the exe's own calls do the work.

  the bank   s103 GetSoundBankName answers "VX_ENEMY_<tag>": the stand-in's Init (822510C8, 822521B4..82252294) then
             loads "<mount>:\\data\\sound\\VX_ENEMY_<tag>" from the enemy's own package with 825912B8, as Dracula's
             module does for its voices. It answers only when the bank is neither queued (the loader's request ring
             0x8291A2A0, a type-1 record) nor loaded (an in-use entry of the sound-bank list *0x8291CCF8) under a path
             ending in "_ENEMY_<tag>.xsb" (either voice language), and there is room (live requests *0x82902840 <= 28,
             at least 4 of the 64 jobs 0x8291C420 free): Init runs for every placed copy, and the game would load the
             bank again for each (ENEMY_SOUNDS_RUNTIME.md §6). And at most once a stage per module (g_snd_tried: a
             load that fails, heap full, leaves nothing in the lists, and each try holds 2 jobs till stage end): the
             stage is the stage manager *0x8291D9C8 and its elapsed seconds (+0x50), which start at 0 each stage;
             s5 keeps the largest elapsed seen (snd_s5), so a new stage at the same manager address is told by a
             smaller one. Both lists must have room too, and a pending unload (a type-2 ring record) means "not
             loaded" (it is about to go). Otherwise 0.
  own sound  snd_own(this, i): a 12-byte record {cue name pointer, x, y} on the s94 queue (+252); the exe's drain
             82257310 plays it with 82239218(name, x, y, 0) and clears the queue (s99). Cue i is VX_<tag>_S<ii>.
  game sound snd_game(this, id): {id, x, y} on the s95 queue (+236) -> 82250AD8(id, x, y), the call base-game and DLC
             enemies use for `sound N`.
  _pushq     the queues grow through the exe's allocator as the shot queue does (guestlib._pushreq); at most 8 records
             queued each, else the sound is dropped. x, y: the enemy's position (+164 / +168).

Sounds: guestlib.EnemySpec(sounds=...) takes {"tag", "count", "hurt", "death", "shots"}; hurt / death / each shot's
entry is None, ("own", i) or ("game", n). check_sounds() validates it. Users: guestlib (s31 hurt, s32 death, s103),
ailib (ai_shoot's shot sound, the script's ai_gsound / ai_osound), aicomp (EXT 38 / 43).
"""
import re
import struct

from .. import enemysounds as es

Q_OWN, Q_GAME = 252, 236               # the s94 / s95 queues (std::vector, +4 first, +8 last, +12 end)
REC = 12
MAX_QUEUED = 8
POS_X, POS_Y = 164, 168                # the position the exe pushes (floats)
HP = 488                               # its HP as pushed (float)
RING, RING_N, RING_REC, RING_PATH = 0x8291A2A0, 32, 0x10C, 0xC
LIVE, LIVE_MAX = 0x82902840, 28
JOBS, JOBS_N, JOB, JOBS_FREE_MIN = 0x8291C420, 64, 0x1C, 4
SB_CAP, SB_PTR, ENTRY, ENTRY_HANDLE, SB_MAX = 0x8291CCF4, 0x8291CCF8, 0x10C, 0x100, 64
SB_COUNT, WB_COUNT, WB_CAP = 0x8291CCE4, 0x8291CCE8, 0x8291CCEC   # (both lists refuse at their capacity, silently)
STAGE_MGR, MGR_ELAPSED = 0x8291D9C8, 0x50   # the stage: another manager or a smaller elapsed time is a new one
PATH_MAX = 0x100
GAME_MAX = 0x10000                     # a game sound number (the engines' a0 < 0x10000)
NAME_RE = re.compile(r"DLL_([A-Za-z0-9]{5})\Z")


class SoundSpecError(ValueError):
    pass


def own_tag(name):
    """DLL_Gloop -> O_Gloop (its build name: the tag is in its XEX; "_" added after a final SEL, which the game would
    put in its never-unloaded group with Japanese voices: hodai_sound.h)."""
    m = NAME_RE.match(str(name))
    if not m:
        raise SoundSpecError("bad enemy name %r" % str(name)[:20])
    tag = "O_" + m.group(1)
    return tag + "_" if tag.endswith("SEL") else tag


def _ref_ok(r, count):
    return r is None or (isinstance(r, tuple) and len(r) == 2 and (
        (r[0] == "own" and isinstance(r[1], int) and 0 <= r[1] < count) or
        (r[0] == "game" and isinstance(r[1], int) and not isinstance(r[1], bool) and 0 <= r[1] < GAME_MAX)))


def check_sounds(sounds, n_shots=0):
    """guestlib's sounds argument checked -> the clean dict (shots padded to n_shots with None)."""
    if not isinstance(sounds, dict):
        raise SoundSpecError("bad sounds")
    tag, count = sounds.get("tag"), sounds.get("count", 0)
    if not (isinstance(count, int) and 0 <= count <= es.MAX_SOUNDS) or not (isinstance(tag, str) and es.TAG_RE.match(tag)):
        raise SoundSpecError("bad sounds tag or count")
    shots = list(sounds.get("shots") or [])
    if len(shots) > max(n_shots, 0):
        raise SoundSpecError("a sound for a shot it does not have")
    shots += [None] * (n_shots - len(shots))
    out = {"tag": tag, "count": count, "hurt": sounds.get("hurt"), "death": sounds.get("death"), "shots": shots}
    for r in [out["hurt"], out["death"]] + shots:
        if not _ref_ok(r, count):
            raise SoundSpecError("bad sound reference %r" % (r,))
    return out


def bank(spec_sounds):
    return es.bank_name(spec_sounds["tag"])


def suffix(spec_sounds):
    """What a queued or loaded path of its bank ends with, in either voice language."""
    return "_ENEMY_%s.xsb" % spec_sounds["tag"]


def _cstr(s):
    b = s.encode("ascii") + b"\0"
    return b.ljust((len(b) + 3) & ~3, b"\0")


# ---------------------------------------------------------------------- guest code
def add_library(m, spec):
    """The routines and data for spec.sounds (a module with spec.sounds only)."""
    snd = spec.sounds
    _pushq(m)
    f = m.func("snd_game")               # (this, r4 id)
    f.enter()
    f.mr(5, 4)
    f.li(4, Q_GAME)
    f.bl("_pushq")
    f.leave()
    if not snd["count"]:
        return
    for i in range(snd["count"]):
        m.ro("s_cue%d" % i, _cstr(es.cue_name(snd["tag"], i)))
    m.ro("t_cues", lambda sym: struct.pack(">%dI" % snd["count"], *(sym["s_cue%d" % i] for i in range(snd["count"]))),
         size=4 * snd["count"])
    m.ro("s_bank", _cstr(bank(snd)))
    m.ro("s_sfx", _cstr(suffix(snd)))
    f = m.func("snd_own")                # (this, r4 i): cue i, if it has one
    f.enter()
    f.cmplwi(6, 4, snd["count"])
    f.bc("ge", 6, ".out")
    f.slwi(9, 4, 2)
    f.la(10, "t_cues")
    f.lwzx(5, 10, 9)
    f.li(4, Q_OWN)
    f.bl("_pushq")
    f.label(".out")
    f.leave()
    _endswith(m, len(suffix(snd)))
    _bankname(m)


def play(f, ref, this):
    """Code for one sound reference (None: nothing), `this` in register `this`; f must have a frame."""
    if ref is None:
        return
    f.mr(3, this)
    f.li32(4, ref[1])
    f.bl("snd_own" if ref[0] == "own" else "snd_game")


def _pushq(m):
    """_pushq(r3 = this, r4 = the queue's offset, r5 = the record's first word): push {r5, x, y} onto that queue,
    growing it through the exe's allocator (capacity doubles, at least 4). Dropped when MAX_QUEUED are queued or the
    allocation fails."""
    f = m.func("_pushq")
    f.enter(saves=(31, 30, 29, 28, 27))
    f.mr(31, 3)
    f.add(30, 3, 4)                      # the vector
    f.mr(27, 5)
    f.lwz(11, 4, 30)
    f.lwz(10, 8, 30)
    f.subf(9, 11, 10)
    f.cmplwi(6, 9, MAX_QUEUED * REC)
    f.bc("ge", 6, ".out")
    f.lwz(8, 12, 30)
    f.addi(9, 10, REC)
    f.cmplwi(6, 11, 0)
    f.bc("eq", 6, ".grow")
    f.cmplw(6, 9, 8)
    f.bc("le", 6, ".room")
    f.label(".grow")
    f.subf(9, 11, 8)
    f.li(8, REC)
    f.divwu(29, 9, 8)
    f.slwi(29, 29, 1)
    f.cmplwi(6, 29, 4)
    f.bc("ge", 6, ".cap")
    f.li(29, 4)
    f.label(".cap")
    f.mulli(3, 29, REC)
    f.la(11, "g_allocate")
    f.lwz(11, 0, 11)
    f.call_ptr(11)
    f.cmplwi(6, 3, 0)
    f.bc("eq", 6, ".out")
    f.mr(28, 3)
    f.lwz(4, 4, 30)
    f.lwz(5, 8, 30)
    f.mr(6, 28)
    f.label(".copy")
    f.cmplw(6, 4, 5)
    f.bc("ge", 6, ".copied")
    f.lwz(0, 0, 4)
    f.stw(0, 0, 6)
    f.addi(4, 4, 4)
    f.addi(6, 6, 4)
    f.b(".copy")
    f.label(".copied")
    f.lwz(3, 4, 30)
    f.cmplwi(6, 3, 0)
    f.bc("eq", 6, ".nofree")
    f.la(11, "g_free")
    f.lwz(11, 0, 11)
    f.call_ptr(11)
    f.label(".nofree")
    f.lwz(9, 8, 30)
    f.lwz(10, 4, 30)
    f.subf(9, 10, 9)
    f.add(9, 28, 9)
    f.stw(28, 4, 30)
    f.stw(9, 8, 30)
    f.mulli(10, 29, REC)
    f.add(10, 28, 10)
    f.stw(10, 12, 30)
    f.label(".room")
    f.lwz(11, 8, 30)
    f.stw(27, 0, 11)
    f.lwz(0, POS_X, 31)
    f.stw(0, 4, 11)
    f.lwz(0, POS_Y, 31)
    f.stw(0, 8, 11)
    f.addi(11, 11, REC)
    f.stw(11, 8, 30)
    f.label(".out")
    f.leave()


def _endswith(m, n):
    """_sfx(r3 = a path, at most PATH_MAX bytes) -> r3 1 when it ends with s_sfx (n bytes), else 0. A leaf: r3-r10."""
    f = m.func("_sfx")
    f.li(5, 0)
    f.label(".len")
    f.cmplwi(6, 5, PATH_MAX)
    f.bc("ge", 6, ".no")                 # (no NUL in the buffer: not ours)
    f.lbzx(6, 3, 5)
    f.cmpwi(6, 6, 0)
    f.bc("eq", 6, ".got")
    f.addi(5, 5, 1)
    f.b(".len")
    f.label(".got")
    f.cmplwi(6, 5, n)
    f.bc("lt", 6, ".no")
    f.add(7, 3, 5)
    f.addi(7, 7, -n)
    f.la(8, "s_sfx")
    f.li(9, 0)
    f.label(".cmp")
    f.lbzx(6, 7, 9)
    f.lbzx(10, 8, 9)
    f.cmpw(6, 6, 10)
    f.bc("ne", 6, ".no")
    f.addi(9, 9, 1)
    f.cmplwi(6, 9, n)
    f.bc("lt", 6, ".cmp")
    f.li(3, 1)
    f.blr()
    f.label(".no")
    f.li(3, 0)
    f.blr()


def _stage(f):
    """r9 = the stage manager (0 none), f1 = its elapsed seconds (0.0 without one); uses r11, r12, the frame's 0x50."""
    f.li32(11, STAGE_MGR)
    f.lwz(9, 0, 11)
    f.li(0, 0)
    f.stw(0, 0x50, 1)
    f.lfs(1, 0x50, 1)
    f.cmplwi(6, 9, 0)
    f.bc("eq", 6, ".nomgr")
    f.lfs(1, MGR_ELAPSED, 9)
    f.label(".nomgr")


def _bankname(m):
    """s103 GetSoundBankName -> s_bank, or 0 when it was asked for this stage already, its bank is queued or loaded,
    or the loader has no room."""
    m.rw("g_snd_mgr", 4, align=4)
    m.rw("g_snd_el", 4, align=4)
    m.rw("g_snd_tried", 4, align=4)
    f = m.func("snd_s5")                 # (each frame of each copy: the largest elapsed time of this stage)
    f.enter(extra=8)
    _stage(f)
    f.la(12, "g_snd_mgr")
    f.lwz(10, 0, 12)
    f.cmplw(6, 9, 10)
    f.bc("ne", 6, ".out")
    f.la(12, "g_snd_el")
    f.lfs(2, 0, 12)
    f.fcmpu(6, 1, 2)
    f.bc("le", 6, ".out")
    f.bc("lt", 6, ".out")
    f.stfs(1, 0, 12)
    f.label(".out")
    f.leave()
    f = m.func("snd_s103")
    f.enter(saves=(31, 30, 29), extra=8)
    _stage(f)                            # a new stage: not tried yet
    f.la(12, "g_snd_mgr")
    f.lwz(10, 0, 12)
    f.la(11, "g_snd_el")
    f.lfs(2, 0, 11)
    f.cmplw(6, 9, 10)
    f.bc("ne", 6, ".new")
    f.fcmpu(6, 1, 2)
    f.bc("ge", 6, ".same")
    f.bc("eq", 6, ".same")
    f.label(".new")
    f.stw(9, 0, 12)
    f.stfs(1, 0, 11)
    f.li(0, 0)
    f.la(12, "g_snd_tried")
    f.stw(0, 0, 12)
    f.label(".same")
    f.la(12, "g_snd_tried")
    f.lwz(0, 0, 12)
    f.cmpwi(6, 0, 0)
    f.bc("ne", 6, ".none")
    f.li32(11, LIVE)                     # room: live requests <= LIVE_MAX ...
    f.lwz(10, 0, 11)
    f.cmplwi(6, 10, LIVE_MAX)
    f.bc("gt", 6, ".none")
    for cnt, cap in ((SB_COUNT, SB_CAP), (WB_COUNT, WB_CAP)):   # ... both lists below their capacity ...
        f.li32(11, cnt)
        f.lwz(10, 0, 11)
        f.li32(11, cap)
        f.lwz(9, 0, 11)
        f.cmplw(6, 10, 9)
        f.bc("ge", 6, ".none")
    f.li32(11, JOBS)                     # ... and JOBS_FREE_MIN jobs free
    f.li(9, 0)
    f.li(10, JOBS_N)
    f.mtctr(10)
    f.label(".job")
    f.lwz(8, 0, 11)
    f.cmpwi(6, 8, -1)
    f.bc("ne", 6, ".jobn")
    f.addi(9, 9, 1)
    f.label(".jobn")
    f.addi(11, 11, JOB)
    f.bdnz(".job")
    f.cmplwi(6, 9, JOBS_FREE_MIN)
    f.bc("lt", 6, ".none")
    f.li32(31, RING)                     # queued: a load request naming it; r29 = 1 when an unload is pending
    f.li(30, RING_N)
    f.li(29, 0)
    f.label(".ring")
    f.lwz(8, 0, 31)
    f.cmpwi(6, 8, 2)
    f.bc("ne", 6, ".ringl")
    f.li(29, 1)
    f.label(".ringl")
    f.cmpwi(6, 8, 1)
    f.bc("ne", 6, ".ringn")
    f.addi(3, 31, RING_PATH)
    f.bl("_sfx")
    f.cmpwi(6, 3, 0)
    f.bc("ne", 6, ".none")
    f.label(".ringn")
    f.addi(31, 31, RING_REC)
    f.addi(30, 30, -1)
    f.cmpwi(6, 30, 0)
    f.bc("gt", 6, ".ring")
    f.cmpwi(6, 29, 0)                    # (an unload pending: whatever the list says, it is going)
    f.bc("ne", 6, ".yes")
    f.li32(11, SB_PTR)                   # loaded: an in-use sound-bank entry naming it
    f.lwz(31, 0, 11)
    f.cmplwi(6, 31, 0)
    f.bc("eq", 6, ".yes")
    f.li32(11, SB_CAP)
    f.lwz(30, 0, 11)
    f.cmplwi(6, 30, SB_MAX)
    f.bc("le", 6, ".sb")
    f.li(30, SB_MAX)
    f.label(".sb")
    f.cmpwi(6, 30, 0)
    f.bc("le", 6, ".yes")
    f.lwz(8, ENTRY_HANDLE, 31)
    f.cmplwi(6, 8, 0)
    f.bc("eq", 6, ".sbn")
    f.mr(3, 31)
    f.bl("_sfx")
    f.cmpwi(6, 3, 0)
    f.bc("ne", 6, ".none")
    f.label(".sbn")
    f.addi(31, 31, ENTRY)
    f.addi(30, 30, -1)
    f.b(".sb")
    f.label(".yes")
    f.li(0, 1)                           # (asked for: not again this stage, whether it loads or not)
    f.la(12, "g_snd_tried")
    f.stw(0, 0, 12)
    f.la(3, "s_bank")
    f.b(".ret")
    f.label(".none")
    f.li(3, 0)
    f.label(".ret")
    f.leave()
