"""Selftest of hodlib/sotn_audio.py: SotN sound table and scripts, register streams, the two XACT banks.

  .venv/Scripts/python.exe -I tools/hodlib/test_sotn_audio.py

No game is needed: a synthetic disc (DRA.BIN with a small VAB, sound table and script, a PS-X EXE whose pitch routine
returns 1000h, SERVANT VABs) builds both banks end to end. If the player's own "Castlevania - Symphony of the Night
(USA).chd" is in the repo root, the real banks are built from it too (read only; nothing is written) and timed.
"""
import hashlib
import os
import struct
import sys
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import ps1audio as P  # noqa: E402
from hodlib import sotn_audio as S  # noqa: E402
from hodlib import xact  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def raises(fn, exc, what):
    try:
        fn()
    except exc as e:
        check(True, "%s (%s)" % (what, e))
        return
    check(False, what + " (no error)")


# ------------------------------------------------------------------------------------------------ synthetic disc

def make_vab():
    """One program (5) with two tones, two short one-shot samples (as test_ps1audio's VAB, both one-shots)."""
    vh = bytearray(0x820 + 0x200 + 0x200)
    struct.pack_into("<4sIIIHHHHBBBBI", vh, 0, b"pBAV", 7, 0, 0, 0xEEEE, 1, 2, 2, 127, 64, 0, 0, 0xFFFFFFFF)
    vh[0x20 + 5 * 16:0x20 + 5 * 16 + 5] = bytes([2, 100, 8, 0, 70])
    for s, (center, fine, vag) in enumerate(((60, 0, 1), (60, 0, 2))):
        o = 0x820 + s * 32
        vh[o:o + 8] = bytes([8, 0, 90, 64, center, fine, 0, 127])
        struct.pack_into("<HHHH", vh, o + 16, 0x00FF, 0x5FC0, 5, vag)
    struct.pack_into("<HHH", vh, 0xA20, 2, 8, 4)      # VAG 0 skip 16 bytes, VAG 1 = 64 bytes, VAG 2 = 32 bytes
    blk = P.encode_block
    vb = (bytes(16) + blk([3] * 28) + blk([-3] * 28) + blk([3] * 28) + blk([2] * 28, 0, 0, 1)
          + blk([5] * 28) + blk([-5] * 28, 0, 0, 1))
    return bytes(vh), vb


def make_exe():
    """A PS-X EXE whose routine at 0x8002B13C returns 1000h (jr ra; ori v0, zero, 0x1000)."""
    addr, size = 0x8002B000, 0x800
    exe = bytearray(0x800 + size)
    exe[:8] = b"PS-X EXE"
    struct.pack_into("<4I", exe, 0x10, addr, 0, addr, size)
    struct.pack_into("<2I", exe, 0x800 + 0x13C, 0x03E00008, 0x34021000)
    return bytes(exe)


ROW_PLAIN = 0x600
ROW_SCRIPT = 0x601


def make_dra(rows):
    """rows: {sound id: 7 bytes}. Adds the plain row 0x600 and the script row 0x601 (script 3: two events)."""
    vh, vb = make_vab()
    dra = bytearray(S.VB_RANGE[1] + 0x100)
    dra[S.VH_RANGE[0]:S.VH_RANGE[0] + len(vh)] = vh
    dra[S.VB_RANGE[0]:S.VB_RANGE[0] + len(vb)] = vb
    rows = dict(rows)
    rows.setdefault(ROW_PLAIN, [0, 5, 60, 127, 0, 0, 30])
    rows.setdefault(ROW_SCRIPT, [9, 3, 0, 100, 0, 0, 30])
    for sid, row in rows.items():
        at = S.SOUND_TABLE + (sid - S.FIRST_ID) * S.ROW
        dra[at:at + 7] = bytes(row)
    script = 0x20A00
    struct.pack_into("<I", dra, S.SCRIPT_POINTERS + 4 * 4, S.DRA_BASE + script)
    dra[script:script + 13] = bytes([0, 5, 60, 0, 127, 9, 0, 5, 60, 1, 64, 0, 0xFF])
    return dra


class FakeDisc:
    def __init__(self, files):
        self.files = files

    def read_file(self, path):
        if path not in self.files:
            raise ValueError("%s is not on the disc" % path)
        return self.files[path]


def fake_disc(rows=None):
    vh, vb = make_vab()
    files = {"DRA.BIN": bytes(make_dra(rows or {})), "SLUS_000.67": make_exe()}
    for name in ("SD_FAIRY", "SD_DEVIL", "SD_SWORD"):
        files["SERVANT/%s.VH" % name], files["SERVANT/%s.VB" % name] = vh, vb
    return FakeDisc(files)


# ------------------------------------------------------------------------------------------------ CVHDmods' bank layout
# Written from the layout CVHDmods' builders produce (build_shield_audio.soundbank / wavebank), field by field, to
# check that pack_banks lays its banks out the same way.

RPC = bytes.fromhex("0017050000021f0000023f0000025f0000027f0000029f")


def reference_xsb(name, cues):
    """cues: [(cue name, category, volume)] -> CVHDmods' XSB with checksum 0."""
    n = len(cues)
    rec = 12 + len(RPC)
    o_sounds = 138 + 64
    o_cues = o_sounds + n * rec
    o_hash = o_cues + n * 15
    o_hvals = o_hash + 32
    o_names = o_hvals + n * 6
    sounds = cue_tab = hvals = names = b""
    for i, (cue, category, volume) in enumerate(cues):
        sounds += struct.pack(">BHBhBHHB", 2, category, volume, 0, 255, rec, i, 0) + RPC
        cue_tab += struct.pack(">BIIBHHB", 4, o_sounds + i * rec, 0xFFFFFFFF, 1, 0, 0, 0x10)
        hvals += struct.pack(">IH", o_names + len(names), i + 1 if i < n - 1 else 0xFFFF)
        names += cue.encode() + b"\0"
    head = b"KBDS" + struct.pack(">HHH", 46, 43, 0) + bytes(8) + b"\x03"
    head += struct.pack(">HHHHBHHH", 0, n, 0, 16, 1, n, 0, len(names))
    head += struct.pack(">10I", 0xFFFFFFFF, o_cues, o_names, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 138, o_hash, o_hvals,
                        o_sounds)
    head += name.encode().ljust(64, b"\0")
    return head + name.encode().ljust(64, b"\0") + sounds + cue_tab + bytes(32) + hvals + names


def reference_xwb(name, pcms_be):
    def align(x):
        return (x + 2047) & ~2047
    meta = payload = b""
    for data in pcms_be:
        off = align(len(payload))
        payload += bytes(off - len(payload)) + data
        fmt = (2 << 2) | (44100 << 5) | (4 << 23) | (1 << 31)
        meta += struct.pack(">6I", (len(data) // 4) << 4, fmt, off, len(data), 0, 0)
    bank = struct.pack(">II64sIIIIQ", 0, len(pcms_be), name.encode(), 24, 0, 2048, 0, 0)
    start = align(148 + len(meta))
    head = b"DNBW" + struct.pack(">II", 46, 44) + struct.pack(">10I", 52, 96, 148, len(meta), 0, 0, 0, 0, start,
                                                                len(payload))
    return head + bank + meta + bytes(start - 148 - len(meta)) + payload


# ------------------------------------------------------------------------------------------------ tests

def test_sound_table():
    dra = make_dra({0x605: [0, 7, 48, 64, 0, 3, 20]})
    row, ev = S.sound_events(dra, 0x605)
    check(row == [0, 7, 48, 64, 0, 3, 20] and ev == [dict(vab=0, prog=7, note=48, volume=(127 * 64) >> 7, tone=3,
                                                          tick=0)],
          "plain row: one event, volume (127 x row volume) >> 7, the row's tone")
    row, ev = S.sound_events(dra, ROW_SCRIPT)
    eff = (127 * 100) >> 7
    check([(e["prog"], e["note"], e["tone"], e["volume"], e["tick"]) for e in ev]
          == [(5, 60, 0, (eff * 127) >> 7, 0), (5, 60, 1, (eff * 64) >> 7, 10)],
          "script row: events vab/prog/note/tone/volume/wait, volume scaled by the row, ticks advance wait + 1")
    raises(lambda: S.sound_row(dra, 0x5FF), S.SotnAudioError, "an id below 0x600 is refused")
    raises(lambda: S.sound_row(dra, 0x600 + (S.SCRIPTS[0] - S.SOUND_TABLE) // 7), S.SotnAudioError,
           "an id past the sound table is refused")
    bad = bytearray(dra)
    struct.pack_into("<I", bad, S.SCRIPT_POINTERS + 4 * 4, S.DRA_BASE + 0x100)
    raises(lambda: S.sound_events(bad, ROW_SCRIPT), S.SotnAudioError, "a script pointer outside the script area")
    bad = bytearray(dra)
    struct.pack_into("<I", bad, S.SCRIPT_POINTERS + 4 * 4, S.DRA_BASE + S.SCRIPTS[1] - 4)
    bad[S.SCRIPTS[1] - 4:S.SCRIPTS[1]] = b"\0\0\0\0"
    raises(lambda: S.sound_events(bad, ROW_SCRIPT), S.SotnAudioError, "a script running past the area is refused")


def test_clip():
    disc = fake_disc()
    src = S.SotnSource(disc, check_exe=False)
    try:
        pcm, e = S.build_clip(src, ROW_SCRIPT)
        check(e["frames"] * 4 == len(pcm) and 0 < e["peak"] < 32767, "script clip renders (%d frames, peak %d)"
              % (e["frames"], e["peak"]))
        got = [(v["voice"], v["tone"], v["start_frame"]) for v in e["voices"]]
        check(got == [(0, 0, 0), (1, 1, 0), (0, 1, 7350)],
              "script events become voices at their ticks (tick 10 = frame 7350, pair 0 free again, tone 1 only "
              "has no second tone): %s" % got)
        events = [dict(ev) for ev in e["events"]]
        w, _rep, tail = P.vab_event_stream(events, src.vab("common")[0], pitch=lambda c, f, n: 0x1000)
        check(e["register_stream_sha256"] == hashlib.sha256(P.pack_register_stream(w)).hexdigest(),
              "register stream = ps1audio.vab_event_stream with the disc's pitch (<III triples, as CVHDmods' file)")
        ref = P.trim_render(P.render_stream(src.vab("common")[1], w, P.stream_end(tail)))[0]
        check(ref == pcm, "the clip is render_stream + trim_render of that stream")
        check(e["wav_sha256"] == hashlib.sha256(P.wav_bytes(pcm)).hexdigest(), "wav_sha256 covers the WAV of the clip")
        check(e["pitch_formula_mismatches"] == [] and all(v["pitch"] == 0x1000 for v in e["voices"]),
              "pitch comes from the EXE's routine (1000h) and equals the formula at note = center")
        raises(lambda: S.build_clip(src, ROW_SCRIPT, "SD_FAIRY", 2), S.SotnAudioError,
               "a sound whose events name another VAB slot is refused")
    finally:
        src.close()
    disc = fake_disc({0x610: [0, 5, 72, 127, 0, 0, 30]})
    src = S.SotnSource(disc, check_exe=False)
    try:
        _pcm, e = S.build_clip(src, 0x610)
        check(e["pitch_formula_mismatches"] and e["pitch_formula_mismatches"][0]["disc"] == 0x1000
              and e["pitch_formula_mismatches"][0]["formula"] == P.note_to_pitch(60, 0, 72),
              "a disc pitch that differs from note_to_pitch is reported")
    finally:
        src.close()
    raises(lambda: S.SotnSource(FakeDisc({"DRA.BIN": bytes(0x1000), "SLUS_000.67": make_exe()}), check_exe=False),
           S.SotnAudioError, "a DRA.BIN without the VAB is refused")


def test_pack():
    for n in (1, 2, 17):
        clips, pcms = [], []
        for i in range(n):
            frames = 100 + 37 * i
            pcm = struct.pack("<%dh" % (2 * frames), *[((k * 97 + i) % 2001) - 1000 for k in range(2 * frames)])
            cat, vol = (30, 90) if i % 3 else (9, 56 + i)
            clips.append(dict(cue="SE_XX_%04X" % (0x600 + i), pcm=pcm, category=cat, volume=vol))
            pcms.append(P.to_big_endian(pcm))
        xsb, xwb = S.pack_banks("SE_TEST", clips)
        ref = reference_xsb("SE_TEST", [(c["cue"], c["category"], c["volume"]) for c in clips])
        check(len(xsb) == len(ref) and xsb[:8] == ref[:8] and xsb[10:] == ref[10:],
              "%d cue(s): XSB = CVHDmods' layout byte for byte except the checksum" % n)
        check(xact.fcs16(xsb[0x12:]) == xsb[8] | xsb[9] << 8, "XSB checksum is the FCS-16 (CVHDmods leaves 0)")
        check(xwb == reference_xwb("SE_TEST", pcms), "%d cue(s): XWB = CVHDmods' layout byte for byte" % n)
        sb = xact.read_soundbank(xsb)
        wb = xact.read_wavebank(xwb)
        check([c.name for c in sb.cues] == [c["cue"] for c in clips] and len(sb.sounds) == n
              and all(s.rpc == RPC and s.track == i for i, s in enumerate(sb.sounds))
              and [(s.category, s.volume) for s in sb.sounds] == [(c["category"], c["volume"]) for c in clips],
              "%d cue(s): XSB parses back (names, categories, volumes, tracks, RPC; checksum checked)" % n)
        check([e.data for e in wb.entries] == pcms and all(e.fmt.rate == 44100 and e.fmt.channels == 2
                                                           for e in wb.entries),
              "%d cue(s): XWB parses back to the big-endian PCM, 44.1 kHz stereo" % n)
    raises(lambda: S.pack_banks("X", []), S.SotnAudioError, "an empty bank is refused")
    raises(lambda: S.pack_banks("X", [dict(cue="A", pcm=b"\0" * 6, category=9, volume=68)]), S.SotnAudioError,
           "PCM that is not whole stereo frames is refused")


def test_usa_only():
    disc = fake_disc()
    raises(lambda: S.SotnSource(disc), S.SotnAudioError, "a disc whose SLUS_000.67 isn't the USA one is refused")
    raises(lambda: S.SotnSource(FakeDisc({})), S.SotnAudioError, "a disc without SotN's files is refused")


def test_banks_synthetic():
    real, files = S.USA_EXE_SHA256, S.USA_FILE_SHA256
    S.USA_FILE_SHA256 = {}   # (the synthetic files stand in for the USA ones)
    try:
        _banks_synthetic()
    finally:
        S.USA_EXE_SHA256, S.USA_FILE_SHA256 = real, files


def _banks_synthetic():
    rows = {sid: [0, 5, 60, 100, 0, 0, 30] for sid in S.SHIELD_ROD_IDS}
    for sid, bank, slot, _c, _v, _l in S.familiar_plan():
        rows[sid] = [slot, 5, 60, 100, 0, 0, 30]
    disc = fake_disc(rows)
    S.USA_EXE_SHA256 = hashlib.sha256(make_exe()).hexdigest()   # (the synthetic program stands in for the USA one)
    files, rep = S.shield_rod_bank(disc)
    sb = xact.read_soundbank(files["SE_SHIELDROD.xsb"])
    check(sorted(files) == ["SE_SHIELDROD.xsb", "SE_SHIELDROD.xwb"] and sb.name == "SE_SHIELDROD"
          and [c.name for c in sb.cues] == ["SE_SR_%04X" % s for s in S.SHIELD_ROD_IDS]
          and all((s.category, s.volume) == (9, 68) for s in sb.sounds),
          "Shield Rod bank: 15 cues SE_SR_%04X in id order, category 9, volume 68")
    check(len(rep["cues"]) == 15 and rep["files"]["SE_SHIELDROD.xsb"] == hashlib.sha256(
        files["SE_SHIELDROD.xsb"]).hexdigest() and "common" in rep["sources"], "Shield Rod report")
    files2, _ = S.shield_rod_bank(disc, ids=[0x641, 0x634, 0x641])
    check([c.name for c in xact.read_soundbank(files2["SE_SHIELDROD.xsb"]).cues] == ["SE_SR_0634", "SE_SR_0641"],
          "ids= picks, sorts and de-duplicates the cues")
    files, rep = S.familiar_bank(disc)
    sb = xact.read_soundbank(files["SE_FAMILIAR.xsb"])
    want = {"SE_FM_%04X" % sid: (cat, vol) for sid, _b, _s, cat, vol, _l in S.familiar_plan()}
    check(len(sb.cues) == 17 and {c.name: (sb.sounds[c.sound].category, sb.sounds[c.sound].volume)
                                  for c in sb.cues} == want,
          "Familiars bank: 17 cues SE_FM_%04X with their categories and volumes")
    check(want["SE_FM_06B0"] == (9, 56) and want["SE_FM_0885"] == (30, 90) and want["SE_FM_063F"] == (9, 68),
          "Familiars: ghost ring 9/56, voices 30/90, effects 9/68")
    check(set(rep["sources"]) >= {"common", "SD_FAIRY", "SD_DEVIL", "SD_SWORD"}, "Familiars report names its VABs")


def test_plan():
    plan = S.familiar_plan()
    check([p[0] for p in plan] == sorted(sid for sid, _ in S.FAMILIAR_SOUNDS.values()) and len(plan) == 17,
          "familiar plan: 17 sounds sorted by id")
    check(all((p[2] == 0) == (p[1] == "common") for p in plan), "familiar plan: VAB slot 0 common, 2 servant")
    check(set(S.SHIELD_ROD_EXTRA_IDS) <= set(S.SHIELD_ROD_IDS) and len(S.SHIELD_ROD_IDS) == 15
          and not set(S.SHIELD_ROD_UNTRACED_IDS) & set(S.SHIELD_ROD_IDS), "Shield Rod ids: 15, extras included")


# ------------------------------------------------------------------------------------------------ the player's disc

def test_disc():
    chd = os.path.join(ROOT, "Castlevania - Symphony of the Night (USA).chd")
    if not os.path.isfile(chd):
        print("skip SotN disc test (no SotN USA .chd in the repo root)")
        return
    from hodlib import dumps
    disc = dumps.Ps1Disc(chd)
    try:
        sites = S.shield_rod_id_sites(disc)
        check(set(sites) == set(S.SHIELD_ROD_IDS) | set(S.SHIELD_ROD_UNTRACED_IDS),
              "every Shield Rod id is an ori a0 immediate before a sound call in a shield slot (and 0x60C/0x664 "
              "are the only others)")
        check(sites.get(0x641) and len(sites[0x641]) == 13, "0x641 (the cast sound) is in all 13 shield slots")
        total = 0.0
        for fn, name, n in ((S.shield_rod_bank, "SE_SHIELDROD", 15), (S.familiar_bank, "SE_FAMILIAR", 17)):
            t0 = time.perf_counter()
            files, rep = fn(disc)
            dt = time.perf_counter() - t0
            total += dt
            sb = xact.read_soundbank(files[name + ".xsb"])
            wb = xact.read_wavebank(files[name + ".xwb"])
            check(len(sb.cues) == n and len(wb.entries) == n, "%s: %d cues and waves, parse back" % (name, n))
            check(all(0 < c["peak"] < 32767 and c["frames"] > 0 for c in rep["cues"]),
                  "%s: no clip silent or clipped (peaks %d..%d)" % (name, min(c["peak"] for c in rep["cues"]),
                                                                    max(c["peak"] for c in rep["cues"])))
            check(all(c["estimated_frames"] <= c["frames"] <= c["estimated_frames"] + P.RATE for c in rep["cues"]),
                  "%s: every clip lasts its samples' estimated length plus at most 1 s of release" % name)
            check(not rep["pitch_formula_mismatches"],
                  "%s: the disc's _spu_note2pitch equals note_to_pitch for every voice" % name)
            check([e.duration for e in wb.entries] == [c["frames"] for c in rep["cues"]],
                  "%s: wave durations = clip frames" % name)
            print("     %s built in %.2f s: %s" % (name, dt, ", ".join("%s %.2fs" % (c["cue"][-4:], c["seconds"])
                                                                   for c in rep["cues"])))
            print("     xsb %s  xwb %s" % (rep["files"][name + ".xsb"][:16], rep["files"][name + ".xwb"][:16]))
        print("     (both banks: %.2f s)" % total)
        files_a, _ = S.familiar_bank(disc)
        check(files_a == files, "a second build is byte-identical (deterministic)")
    finally:
        disc.close()


def main():
    t0 = time.perf_counter()
    for t in (test_sound_table, test_clip, test_pack, test_usa_only, test_banks_synthetic, test_plan, test_disc):
        print("--", t.__name__)
        t()
    print("%d failure(s), %.1f s" % (len(FAILS), time.perf_counter() - t0))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
