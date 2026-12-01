"""Selftest of the PS1 audio module (hodlib/ps1audio.py): ADPCM, envelopes, pitch, VAB parsing, the SPU renderer.

  .venv/Scripts/python.exe -I tools/hodlib/test_ps1audio.py

No game is needed. If the player's own "Castlevania - Symphony of the Night (USA).chd" is in the repo root, a smoke
test also parses the familiars' SERVANT VABs and DRA.BIN's bank 0 from it and renders a tone (read only; nothing is
written).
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


def samples_of(pcm_le):
    return list(struct.unpack("<%dh" % (len(pcm_le) // 2), pcm_le))


# ------------------------------------------------------------------------------------------------ ADPCM

def test_adpcm():
    nibs = list(range(8)) + list(range(-8, 0)) + list(range(8)) + [-8, -1, 3, -3]
    out, old, older = P.decode_block(P.encode_block(nibs, shift=12, filt=0))
    check(out == nibs, "filter 0, shift 12: samples are the nibbles")
    check((old, older) == (nibs[-1], nibs[-2]), "history = last two samples")
    out, _, _ = P.decode_block(P.encode_block(nibs, shift=0, filt=0))
    check(out == [n << 12 for n in nibs], "shift 0: nibble << 12")
    out13, _, _ = P.decode_block(P.encode_block(nibs, shift=13))
    out9, _, _ = P.decode_block(P.encode_block(nibs, shift=9))
    check(out13 == out9, "shift 13..15 act as 9")
    blk = bytes([0x0C, 0, 0x21] + [0] * 13)
    out, _, _ = P.decode_block(blk)
    check(out[:2] == [1, 2], "low nibble is the first sample")
    out, _, _ = P.decode_block(P.encode_block([0] * 28, 12, 1), old=1000, older=0)
    check(out[:2] == [938, 879], "filter 1 (60/64) with rounding: 1000 -> 938 -> 879")
    out, _, _ = P.decode_block(P.encode_block([0] * 28, 12, 2), old=1000, older=500)
    check(out[0] == (115000 - 26000 + 32) >> 6, "filter 2 (115, -52)")
    out, _, _ = P.decode_block(P.encode_block([0] * 28, 12, 1), old=-1, older=0)
    check(out[0] == -1, "filter prediction floors (arithmetic shift): -1 stays -1")
    out, _, _ = P.decode_block(P.encode_block([7] * 28, 0, 4), old=0x7000, older=0)
    check(out[0] == 0x7FFF and max(out) == 0x7FFF, "saturates at +7FFFh")
    out, _, _ = P.decode_block(P.encode_block([-8] * 28, 0, 4), old=-0x8000, older=0)
    check(out[0] == -0x8000, "saturates at -8000h")
    check(P.block_params(0x5C) == (12, 4) and P.block_params(0x7F) == (9, 4), "filters 5..7 read as 4")
    data = (P.encode_block([1] * 28, 12, 0, P.FLAG_START) + P.encode_block([2] * 28, 12)
            + P.encode_block([3] * 28, 12, 0, P.FLAG_END | P.FLAG_REPEAT) + P.encode_block([4] * 28, 12))
    d = P.decode_sample(data)
    check(d["blocks"] == 3 and d["samples"][-1] == 3 and d["loop_start"] == 0 and d["repeats"],
          "decode_sample stops at the loop-end block, sees loop start and repeat")
    d = P.decode_sample(data[16:])
    check(d["loop_start"] is None and d["blocks"] == 2, "no loop-start block -> loop_start None")
    raises(lambda: P.decode_block(b"\0" * 8), ValueError, "short block refused")


# ------------------------------------------------------------------------------------------------ envelopes

def ticks_until(level, counter, cond, *args, limit=1 << 20):
    n = 0
    while not cond(level) and n < limit:
        level, counter = P.env_tick(level, counter, *args)
        n += 1
    return n, level


def test_envelope():
    n, lv = ticks_until(0, 0, lambda x: x >= 0x7FFF, 11, 0, False, False)
    check(n == 4681 and lv == 0x7FFF, "linear attack shift 11 step +7: 4681 cycles to 7FFFh (%d)" % n)
    n, _ = ticks_until(0, 0, lambda x: x >= 0x7FFF, 13, 0, False, False)
    check(n == 4 * 4681, "linear attack shift 13: a step every 4 cycles (%d)" % n)
    n, _ = ticks_until(0, 0, lambda x: x >= 0x7FFF, 11, 3, False, False)
    check(n == -(-0x7FFF // 4), "linear attack step +4 (%d)" % n)
    lv, c, seq = 0, 0, []
    for _ in range(4):
        lv, c = P.env_tick(lv, c, 0, 0, True, False)
        seq.append(lv)
    check(seq == [0x3800, 0x7000, 0x7E00, 0x7FFF], "exponential attack slows above 6000h: %s" % [hex(x) for x in seq])
    n, lv = ticks_until(0x7FFF, 0, lambda x: x <= 0, 11, 0, False, True)
    check(n == 4096 and lv == 0, "linear release shift 11 (-8): 4096 cycles to 0 (%d)" % n)
    lv, c = P.env_tick(0x7FFF, 0, 0, 0, True, True)
    lv2, c = P.env_tick(lv, c, 0, 0, True, True)
    check((lv, lv2) == (16383, 8191), "exponential decrease shift 0 halves the level: %d, %d" % (lv, lv2))
    lv, c = 0x4000, 0
    for _ in range(100000):
        lv, c = P.env_tick(lv, c, 0x1F, 3, False, False)
    check(lv == 0x4000, "rate 7Fh never steps")
    lv, c = P.env_tick(0x100, 0, 31, 0, False, True)
    check(c == 1 and lv == 0x100, "slowest release still counts (increment 1)")


def dc_ram(value_nibble=7, shift=0, at=0x1000, flags=P.FLAG_START | P.FLAG_END | P.FLAG_REPEAT):
    ram = bytearray(P.RAM_SIZE)
    ram[at:at + 16] = P.encode_block([value_nibble] * 28, shift, 0, flags)
    return ram


def voice_setup(spu, voice=0, adsr1=0x00FF, adsr2=0x1FC0, pitch=0x1000, ssa=0x1000 // 8, vol=0x3FFF):
    at = voice * 16
    for reg, val in ((P.R_MVOLL, 0x3FFF), (P.R_MVOLR, 0x3FFF), (P.R_ATTR, 0xC000), (at + P.V_VOLL, vol),
                     (at + P.V_VOLR, vol), (at + P.V_PITCH, pitch), (at + P.V_SSA, ssa), (at + P.V_ADSR1, adsr1),
                     (at + P.V_ADSR2, adsr2)):
        spu.write(reg, val)


def test_voice_adsr():
    spu = P.Spu(dc_ram())
    # linear attack shift 11 step 0 (bits 14-8 = 0x2C), decay 0, sustain level 15 -> 0x2CFF; sustain frozen,
    # linear release shift 11 -> ADSR2 0x1FC0 | 0x0B
    voice_setup(spu, adsr1=0x2CFF, adsr2=0x1FCB)
    spu.write(P.R_KON0, 1)
    n = 0
    while spu.read(P.V_ENVX) < 0x7FFF and n < 100000:
        spu.run(1)
        n += 1
    check(n == 4681, "voice ENVX reaches 7FFFh 4681 cycles after key on (%d)" % n)
    spu.run(5000)
    check(spu.read(P.V_ENVX) == 0x7FFF and spu.voices[0].phase == P.SUSTAIN, "sustain holds at 7FFFh")
    spu.write(P.R_KOF0, 1)
    n = 0
    while spu.voices[0].phase != P.OFF and n < 100000:
        spu.run(1)
        n += 1
    check(n == 4096 and spu.read(P.V_ENVX) == 0, "release after key off: 4096 cycles to silence (%d)" % n)
    check(spu.active_voices() == [], "voice is off after its release")
    # decay to a sustain level: exponential decay shift 4 to level (7+1)*800h = 4000h
    spu = P.Spu(dc_ram())
    voice_setup(spu, adsr1=0x0047, adsr2=0x1FC0)       # attack shift 0, decay shift 4, sustain level 7
    spu.write(P.R_KON0, 1)
    spu.run(20000)
    lv = spu.read(P.V_ENVX)
    check(spu.voices[0].phase == P.SUSTAIN and 0x3F00 <= lv <= 0x4000, "decay stops at the sustain level (%04X)" % lv)


# ------------------------------------------------------------------------------------------------ pitch

def test_pitch():
    check(P.PITCH_TABLE[0] == 0x1000 and P.PITCH_TABLE[192] == 0x2000 and len(P.PITCH_TABLE) == 193,
          "pitch table spans one octave (1000h..2000h)")
    check(all(P.PITCH_TABLE[i] == int(4096 * 2 ** (i / 192)) for i in range(192)), "table = floor(4096*2^(i/192))")
    check(P.note_to_pitch(60, 0, 60) == 0x1000, "note = center -> 1000h (44.1 kHz)")
    check(P.note_to_pitch(60, 0, 72) == 0x2000 and P.note_to_pitch(60, 0, 84) == 0x4000, "octaves up double")
    check(P.note_to_pitch(60, 0, 48) == 0x800 and P.note_to_pitch(60, 0, 36) == 0x400, "octaves down halve")
    check(P.note_to_pitch(60, 0, 61) == P.PITCH_TABLE[16], "one semitone = 16 table steps")
    check(P.note_to_pitch(83, 59, 83) == P.PITCH_TABLE[7], "fine tune 59 -> 7/16 semitone (/8)")
    check(P.note_to_pitch(60, 127, 60, 1) == P.note_to_pitch(60, 0, 61), "fine 128 carries one semitone")
    check(P.note_to_pitch(60, 0, 40) == P.PITCH_TABLE[16 * 4] >> 2, "below an octave: shift right")
    check(P.note_to_pitch(100, 0, 40) == 0x1000 >> 5, "five octaves down: 1000h >> 5")
    raises(lambda: P.note_to_pitch(127, 0, 0), ValueError, "note far below center refused (SDK reads off its table)")
    check(abs(P.pitch_to_rate(0x800) - 22050) < 1e-9 and P.pitch_to_rate(0x8000) == 4 * 44100,
          "pitch_to_rate: 800h = 22050 Hz, capped at 4000h")
    # the pitch counter: a two-block sample; the voice moves to the second block after 28*1000h/pitch cycles
    for pitch, expect in ((0x1000, 28), (0x800, 56), (0x1800, 19), (0x4000, 7), (0x8000, 7), (0x3FFF, 8)):
        ram = bytearray(P.RAM_SIZE)
        ram[0x1000:0x1020] = P.encode_block([1] * 28, 12) + P.encode_block([2] * 28, 12, 0, 7)
        spu = P.Spu(ram)
        voice_setup(spu, pitch=pitch)
        spu.write(P.R_KON0, 1)
        n = 0
        while spu.voices[0].addr == 0x1000 and n < 1000:
            spu.run(1)
            n += 1
        check(n == expect, "pitch %04X: next block after %d cycles (%d)" % (pitch, expect, n))
    # at pitch 1000h the counter's interpolation index stays 0: out = gauss-weighted oldest/older/old/new
    ram = bytearray(P.RAM_SIZE)
    ram[0x1000:0x1010] = P.encode_block([0] * 5 + [7] + [0] * 22, 0, 0, 7)
    spu = P.Spu(ram)
    voice_setup(spu, adsr1=0x00FF)
    spu.write(P.R_KON0, 1)
    spu.run(4)                                        # attack shift 0 linear: +7<<11 per cycle, 7FFFh at cycle 5
    out = samples_of(P._le_bytes(spu.run(12)))[0::2]
    g = P.GAUSS
    pulse = 0x7000
    exp = [(g[0] * pulse) >> 15, (g[256] * pulse) >> 15, (g[511] * pulse) >> 15, (g[255] * pulse) >> 15]
    vox = [(((((x * 0x7FFF) >> 15) * 0x7FFE) >> 15) * 0x7FFE) >> 15 for x in exp]
    check(out[1:5] == vox, "Gaussian taps at index 0 shape a one-sample pulse: %s" % out[1:5])


# ------------------------------------------------------------------------------------------------ register streams

def dc_writes(kon=100, kof=2000, voice=0):
    at = voice * 16
    w = [(0, P.R_MVOLL, 0x3FFF), (0, P.R_MVOLR, 0x3FFF), (0, P.R_ATTR, 0xC000)]
    for reg, val in ((P.V_VOLL, 0x3FFF), (P.V_VOLR, 0x2000), (P.V_PITCH, 0x1000), (P.V_SSA, 0x1000 // 8),
                     (P.V_ADSR1, 0x00FF), (P.V_ADSR2, 0x1FCB)):
        w.append((kon, at + reg, val))
    w.append((kon, P.R_KON0 if voice < 16 else P.R_KON1, 1 << (voice & 15)))
    w.append((kof, P.R_KOF0 if voice < 16 else P.R_KOF1, 1 << (voice & 15)))
    return w


def test_stream():
    ram = dc_ram()
    w = dc_writes()
    pcm = P.render_stream(ram, w, 8000)
    s = samples_of(pcm)
    left, right = s[0::2], s[1::2]
    check(len(left) == 8000, "render_stream gives `end` stereo frames")
    check(not any(left[:100]) and not any(right[:100]), "silent before key on")
    g = P.GAUSS
    interp = sum((g[i] * 0x7000) >> 15 for i in (0, 255, 256, 511))
    env = (interp * 0x7FFF) >> 15
    exp_l = (((env * 0x7FFE) >> 15) * 0x7FFE) >> 15
    exp_r = (((env * 0x4000) >> 15) * 0x7FFE) >> 15
    check(set(left[200:2000]) == {exp_l} and set(right[200:2000]) == {exp_r},
          "sustained DC: L %d R %d (expected %d/%d)" % (left[1000], right[1000], exp_l, exp_r))
    tail = left[2000:2000 + 4200]
    check(all(a >= b for a, b in zip(tail, tail[1:])), "release after key off decays monotonically")
    check(not any(left[2000 + 4097:]) and not any(right[2000 + 4097:]), "silent once the release ends")
    check(P.render_stream(ram, w, 8000) == pcm, "deterministic (same stream, same bytes)")
    check(P.read_register_stream(P.pack_register_stream(w)) == [tuple(x) for x in w], "register file round trip")
    # voice 17 through KON1/KOF1 gives the same output
    check(P.render_stream(ram, dc_writes(voice=17), 8000) == pcm, "voice 17 via KON1/KOF1 matches voice 0")
    # the sample written through TSA/DATA instead of the RAM image
    blk = bytes(ram[0x1000:0x1010])
    up = [(0, P.R_TSA, 0x1000 // 8)] + [(0, P.R_DATA, blk[i] | blk[i + 1] << 8) for i in range(0, 16, 2)]
    check(P.render_stream(bytearray(P.RAM_SIZE), up + w, 8000) == pcm, "SPU RAM writes (TSA + DATA) work")
    # ATTR left at 0: muted
    muted = [x for x in w if x[1] != P.R_ATTR]
    check(not any(samples_of(P.render_stream(ram, muted, 3000))), "ATTR not enabled/unmuted -> silence")
    # ENDX: set when the loop end is reached, cleared by key on
    spu = P.Spu(ram)
    voice_setup(spu)
    spu.write(P.R_KON0, 1)
    check(spu.read(P.R_ENDX0) == 0, "ENDX clear after key on")
    spu.run(28)
    check(spu.read(P.R_ENDX0) == 1, "ENDX set at the loop end")
    # a one-shot: end flag without repeat mutes the voice at the block's end
    one = dc_ram(flags=P.FLAG_END)
    spu = P.Spu(one)
    voice_setup(spu)
    spu.write(P.R_KON0, 1)
    spu.run(27)
    on = spu.voices[0].phase != P.OFF
    spu.run(1)
    check(on and spu.voices[0].phase == P.OFF and spu.read(P.V_ENVX) == 0, "end+mute block silences the voice")
    # sweep volume: exponential decrease from 7FFEh falls toward 0
    spu = P.Spu(ram)
    voice_setup(spu)
    spu.write(P.R_KON0, 1)
    spu.run(100)
    spu.write(P.V_VOLL, 0x8000 | 0x4000 | 0x2000 | (12 << 2))
    a = samples_of(P._le_bytes(spu.run(20000)))[0::2]
    check(a[0] > a[10000] > a[-1] >= 0 and spu.read(0x200) < 0x7FFE, "volume sweep (exp. decrease) fades out")
    # noise voice
    spu = P.Spu(ram)
    voice_setup(spu)
    spu.write(P.R_ATTR, 0xC000 | (0xF << 10) | (3 << 8))
    spu.write(P.R_NON0, 1)
    spu.write(P.R_KON0, 1)
    nz = samples_of(P._le_bytes(spu.run(2000)))[0::2]
    check(len(set(nz[100:])) > 50, "noise voice outputs a varying signal")
    # pitch modulation by voice 0
    spu = P.Spu(ram)
    voice_setup(spu, voice=0)
    voice_setup(spu, voice=1)
    spu.write(P.R_PMON0, 2)
    spu.write(P.R_KON0, 3)
    spu.run(200)
    check(spu.voices[1].addr == 0x1000 and spu.voices[1].counter != spu.voices[0].counter,
          "pitch modulation changes the modulated voice's counter")


def test_reverb():
    ram = bytearray(P.RAM_SIZE)
    ram[0x1000:0x1020] = P.encode_block([7, -8] * 14, 2, 0) + P.encode_block([0] * 28, 0, 0, P.FLAG_END)
    size, regs = P.REVERB_PRESETS["room"]
    base = [(0, P.R_MVOLL, 0x3FFF), (0, P.R_MVOLR, 0x3FFF), (0, P.R_ATTR, 0xC000)]
    for reg, val in ((P.V_VOLL, 0x3FFF), (P.V_VOLR, 0x3FFF), (P.V_PITCH, 0x1000), (P.V_SSA, 0x1000 // 8),
                     (P.V_ADSR1, 0x00FF), (P.V_ADSR2, 0x1FC0)):
        base.append((0, reg, val))
    kon = [(10, P.R_KON0, 1)]
    dry = samples_of(P.render_stream(ram, base + kon, 20000))
    wet_regs = [(0, 0x1C0 + 2 * i, v) for i, v in enumerate(regs)] + [
        (0, P.R_ESA, (P.RAM_SIZE - size) // 8), (0, P.R_EVOLL, 0x3FFF), (0, P.R_EVOLR, 0x3FFF),
        (0, P.R_EON0, 1), (1, P.R_ATTR, 0xC080)]
    t0 = time.perf_counter()
    wet_pcm = P.render_stream(ram, base + wet_regs + kon, 20000)
    dt = time.perf_counter() - t0
    wet = samples_of(wet_pcm)
    check(not any(dry[2 * 200:]), "dry one-shot is silent after it ends")
    check(any(wet[2 * 2000:]), "room reverb keeps a tail after the voice ends")
    check(P.render_stream(ram, base + wet_regs + kon, 20000) == wet_pcm, "reverb render is deterministic")
    print("     (reverb: 20000 frames in %.2f s)" % dt)


# ------------------------------------------------------------------------------------------------ VAB

def make_vab():
    vh = bytearray(0x820 + 0x200 + 0x200)
    struct.pack_into("<4sIIIHHHHBBBBI", vh, 0, b"pBAV", 7, 0, 0, 0xEEEE, 1, 2, 2, 127, 64, 0, 0, 0xFFFFFFFF)
    vh[0x20 + 5 * 16:0x20 + 5 * 16 + 5] = bytes([2, 100, 8, 0, 70])
    for s, (center, fine, lo, hi, vag) in enumerate(((60, 0, 0, 63, 1), (72, 16, 64, 127, 2))):
        o = 0x820 + s * 32
        vh[o:o + 8] = bytes([8, 0, 90, 64, center, fine, lo, hi])
        struct.pack_into("<HHHH", vh, o + 16, 0x80FF, 0x5FC0, 5, vag)
    struct.pack_into("<HHH", vh, 0xA20, 2, 4, 2)      # VAG 0 skip 16 bytes, VAG 1 = 32 bytes, VAG 2 = 16 bytes
    vb = (bytes(16) + P.encode_block([3] * 28, 0) + P.encode_block([3] * 28, 0, 0, 1)
          + P.encode_block([5] * 28, 0, 0, 7))
    return bytes(vh), vb


def test_vab():
    vh, vb = make_vab()
    v = P.parse_vab(vh, vb)
    check(list(v.programs) == [5] and v.programs[5].volume == 100 and v.programs[5].pan == 70,
          "program 5 found with its volume and pan")
    t0, t1 = v.programs[5].tones
    check((t0.center, t0.fine, t0.min_note, t0.max_note, t0.adsr1, t0.adsr2, t0.vag) == (60, 0, 0, 63, 0x80FF,
          0x5FC0, 1), "tone fields (center, fine, key range, ADSR, VAG)")
    check(v.vags == {1: (16, 32), 2: (48, 16)}, "VAG slices follow the size table: %s" % v.vags)
    check(v.tones_for(5, 70) == [t1] and v.tones_for(5, 10) == [t0], "key ranges pick the tone")
    whole = P.parse_vab(vh + vb)
    check(whole.vags == v.vags and whole.sample(2) == vb[48:64], "a whole .VAB parses the same")
    raises(lambda: P.parse_vab(b"XXXX" + vh[4:], vb), P.VabError, "bad magic refused")
    raises(lambda: P.parse_vab(vh, vb[:40]), P.VabError, "VB shorter than the size table refused")
    r = P.render_tone(v, t0, 60, 2000)
    check(r.ended and r.key_off is None and r.peak > 0, "one-shot tone ends by itself: %r" % r)
    r = P.render_tone(v, t1, 72, 3000)
    check(r.key_off == 3000 and r.ended and r.pitch == P.note_to_pitch(72, 16, 72), "looping tone: key off + release")
    w, rep, tail = P.vab_event_stream([dict(tick=0, prog=5, tone=0, note=60, volume=127),
                                       dict(tick=0, prog=5, tone=0, note=60, volume=64)], v)
    check([x["voice"] for x in rep] == [0, 1, 2, 3], "event stream: two tones per event; a busy pair -> next pair")
    w2, rep2, _ = P.vab_event_stream([dict(tick=0, prog=5, tone=0, note=60, volume=127),
                                      dict(tick=1, prog=5, tone=0, note=60, volume=64)], v)
    check([x["voice"] for x in rep2] == [0, 1, 0, 1] and rep2[2]["start_frame"] == 735,
          "event stream: a pair whose estimated end passed is reused (tick 1 = frame 735)")
    check(rep[0]["volume"] == P.voice_volumes(P.tone_volume(127, v.programs[5], t0), 64 + 70 - 64),
          "event volume x program x tone, CVHDmods pan law")
    pcm = P.render_stream(P.vab_ram(vb), w, P.stream_end(tail))
    check(len(pcm) == 4 * P.RATE * 3, "stream_end: at least 3 s")
    xsb, xwb = P.effect_banks("SE_TEST", [dict(cue="SE_T_0001", pcm=r.pcm), dict(cue="SE_T_0002", pcm=pcm[:4000],
                                                                              category=30, volume=90)])
    from hodlib import xact
    sb, wb = xact.read_soundbank(xsb), xact.read_wavebank(xwb)
    check([c.name for c in sb.cues] == ["SE_T_0001", "SE_T_0002"] and len(wb.entries) == 2
          and wb.entries[0].duration == r.frames and wb.entries[1].fmt.rate == 44100
          and sb.sounds[1].category == 30 and sb.sounds[0].rpc == P.DISTANCE_RPC,
          "effect_banks: cues, waves (big-endian PCM), category, distance RPC")
    check(wb.entries[0].data == P.to_big_endian(r.pcm), "wave data is the render, big-endian")
    tr, frames, peak = P.trim_render(r.pcm + bytes(4 * 20000))
    check(frames <= r.frames + P.RATE // 50 and peak == r.peak, "trim_render keeps 20 ms after the last sound")
    raises(lambda: P.trim_render(bytes(4000)), ValueError, "silent render refused")
    check(P.wav_bytes(r.pcm)[:4] == b"RIFF", "wav_bytes")


# ------------------------------------------------------------------------------------------------ review fixes

def vab_with_vag(vag, size2=2):
    """make_vab() with tone 0's VAG number replaced (and VAG 2's size table entry set to size2)."""
    vh, vb = make_vab()
    vh = bytearray(vh)
    struct.pack_into("<H", vh, 0x820 + 22, vag)
    struct.pack_into("<H", vh, 0xA20 + 4, size2)
    return bytes(vh), vb


def test_review_fixes():
    """Fixes from the 2026-11-23 review (one block per finding)."""
    # 1. render_stream / render_tone: bounded output, sane chunk
    ram = dc_ram()
    w = dc_writes() + [(0xFFFFFFFF, P.R_KON0, 1), (10 ** 9, P.R_KOF0, 1)]
    pcm = P.render_stream(ram, w, 8000)
    check(len(pcm) == 4 * 8000 and pcm == P.render_stream(ram, dc_writes(), 8000),
          "render_stream: writes after `end` (u32 clocks) are dropped; the render keeps `end` frames")
    pcm = P.render_stream(bytearray(P.RAM_SIZE), [(0, P.R_ATTR, 0xC000)], 10 ** 12)
    check(len(pcm) == 4 * P.MAX_STREAM_FRAMES, "render_stream: `end` capped at MAX_STREAM_FRAMES (20 s)")
    raises(lambda: P.render_stream(ram, dc_writes(), 100, chunk=0), ValueError, "render_stream chunk 0 refused")
    raises(lambda: P.render_stream(ram, dc_writes(), 100, chunk=-5), ValueError, "render_stream chunk < 0 refused")
    raises(lambda: P.render_stream(ram, [(1.5, P.R_KON0, 1)], 100), ValueError, "fractional write clock refused")
    raises(lambda: P.render_stream(ram, [(1, P.R_KON0)], 100), ValueError, "malformed write refused")
    check(P.render_stream(ram, [(float(c), r, v) for c, r, v in dc_writes()], 3000)
          == P.render_stream(ram, dc_writes(), 3000), "whole-number float clocks are taken as integers")
    vh, vb = make_vab()
    v = P.parse_vab(vh, vb)
    t0, t1 = v.programs[5].tones
    raises(lambda: P.render_tone(v, t1, 72, 100, chunk=0), ValueError, "render_tone chunk 0 refused")
    cap = P.MAX_TONE_FRAMES
    P.MAX_TONE_FRAMES = 3000
    try:
        r = P.render_tone(v, t1, 72, 10 ** 12, max_frames=10 ** 12)
    finally:
        P.MAX_TONE_FRAMES = cap
    check(r.frames == 3000 and not r.ended, "render_tone: max_frames capped at MAX_TONE_FRAMES (%d frames)" % r.frames)

    # 2. tones naming a missing sample are refused (VAG 0 placeholders are accepted: round 2, R2-11);
    #    no raw KeyError from render_tone / vab_event_stream
    for vag, size2, what in ((300, 2, "VAG 300 (above 255)"), (2, 0, "a zero-size VAG")):
        bad_vh, bad_vb = vab_with_vag(vag, size2)
        raises(lambda: P.parse_vab(bad_vh, bad_vb), P.VabError, "tone playing %s refused" % what)

    def no_keyerror(fn, what):
        try:
            fn()
        except P.VabError as e:
            check(True, "%s: VabError (%s)" % (what, e))
        except Exception as e:  # noqa: BLE001
            check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        else:
            check(False, what + " (no error)")
    stray = P.Tone()
    for k in P.Tone.__slots__:
        setattr(stray, k, getattr(t0, k))
    stray.program = 9
    no_keyerror(lambda: P.render_tone(v, stray, 60, 100), "render_tone with an unknown program")
    stray.program, stray.vag = 5, 77
    no_keyerror(lambda: P.render_tone(v, stray, 60, 100), "render_tone with an unknown sample")
    no_keyerror(lambda: P.vab_event_stream([dict(tick=0, prog=9, tone=0, note=60, volume=127)], v),
                "vab_event_stream with an unknown program")
    no_keyerror(lambda: P.vab_event_stream([dict(tick=0, prog=5, tone=2, note=60, volume=127)], v),
                "vab_event_stream with a tone past the program's tones")
    empty = P.parse_vab(vh, vb)
    empty.programs[5].tones = []
    no_keyerror(lambda: P.vab_event_stream([dict(tick=0, prog=5, tone=0, note=60, volume=127)], empty),
                "vab_event_stream with a program without tones")
    no_keyerror(lambda: v.sample(99), "Vab.sample with an unknown VAG")
    no_keyerror(lambda: v.tones_for(9, 60), "Vab.tones_for with an unknown program")

    # 3. pairs, voices and integer types
    ev = [dict(tick=0, prog=5, tone=0, note=60, volume=127)]
    raises(lambda: P.vab_event_stream(ev, v, pairs=0), ValueError, "pairs 0 refused")
    raises(lambda: P.vab_event_stream(ev, v, pairs=13), ValueError, "13 pairs x 2 tones (26 voices) refused")
    w12, rep12, _ = P.vab_event_stream(ev * 12, v, pairs=12)
    check(max(x["voice"] for x in rep12) == 23, "12 pairs use voices up to 23")
    raises(lambda: P.vab_event_stream(ev, v, tones_per_event=25, pairs=1), ValueError, "25 tones per event refused")
    raises(lambda: P.vab_event_stream([dict(ev[0], note=60.5)], v), ValueError, "fractional note refused")
    raises(lambda: P.vab_event_stream([dict(ev[0], tick=1.5)], v), ValueError, "fractional tick refused")
    raises(lambda: P.vab_event_stream([dict(ev[0], note="60")], v), ValueError, "string note refused")
    raises(lambda: P.vab_event_stream([dict(ev[0], tick=-1)], v), ValueError, "negative tick refused")
    raises(lambda: P.vab_event_stream([dict(ev[0], volume=500)], v), ValueError, "volume above 127 refused")
    raises(lambda: P.vab_event_stream([dict(tick=0, prog=5)], v), ValueError, "event without note refused")
    check(P.vab_event_stream([dict(ev[0], note=60.0, tick=0.0)], v)[0] == P.vab_event_stream(ev, v)[0],
          "whole-number float note/tick taken as integers")
    raises(lambda: P.note_to_pitch(60, 0, 60.5), ValueError, "note_to_pitch: fractional note refused")
    check(P.note_to_pitch(60.0, 0, 72.0) == 0x2000, "note_to_pitch: whole-number floats work")
    spu = P.Spu()
    raises(lambda: spu.write(P.R_KON0, 1.5), ValueError, "Spu.write: fractional value refused")
    raises(lambda: spu.write(392.5, 1), ValueError, "Spu.write: fractional register refused")
    spu.write(P.R_ATTR, float(0xC000))
    check(spu.attr == 0xC000, "Spu.write: whole-number float value taken")

    # 4. write_ram: iterative, wraps at 512 KiB, any length
    spu = P.Spu()
    spu.write_ram(P.RAM_SIZE - 2, b"abcd")
    check(spu.ram[-2:] == b"ab" and spu.ram[:2] == b"cd", "write_ram wraps at 512 KiB")
    n = 3 * P.RAM_SIZE + 5
    data = bytes((i * 7 + (i >> 19)) & 0xFF for i in range(n))
    addr = P.RAM_SIZE - 3
    spu = P.Spu()
    spu.write_ram(addr, data)
    exp = bytearray(P.RAM_SIZE)
    for j in range(n - P.RAM_SIZE, n):
        exp[(addr + j) % P.RAM_SIZE] = data[j]
    check(spu.ram == exp, "write_ram with 3.x times the RAM size: the last bytes win, no recursion")

    # 5. effect_banks refuses empty lists and partial frames
    raises(lambda: P.effect_banks("SE_X", []), ValueError, "effect_banks with no clips refused")
    raises(lambda: P.effect_banks("SE_X", [dict(cue="SE_X_1", pcm=bytes(4001))]), ValueError,
           "effect_banks with odd-length PCM refused")
    raises(lambda: P.effect_banks("SE_X", [dict(cue="SE_X_1", pcm=bytes(4002))]), ValueError,
           "effect_banks with a partial stereo frame refused")


def test_review_fixes_round2():
    """Fixes from the second 2026-11-23 review round (one block per finding)."""
    vh, vb = make_vab()
    v = P.parse_vab(vh, vb)
    t0, t1 = v.programs[5].tones
    ev = dict(tick=0, prog=5, tone=0, note=60, volume=127)

    # R2-7. vab_event_stream: prog through _int, integer start, ticks past the stream limit refused
    raises(lambda: P.vab_event_stream([dict(ev, prog=[5])], v), ValueError, "a list as program refused (ValueError)")
    raises(lambda: P.vab_event_stream([dict(ev, prog=5.5)], v), ValueError, "a fractional program refused")
    check(P.vab_event_stream([dict(ev, prog=5.0)], v)[0] == P.vab_event_stream([ev], v)[0],
          "a whole-number float program is taken")
    for tick in (10 ** 400, 1e300):
        try:
            P.vab_event_stream([dict(ev, tick=tick)], v)
            check(False, "a huge tick (%s) was taken" % type(tick).__name__)
        except ValueError as e:
            check(True, "a huge %s tick: ValueError (%s)" % (type(tick).__name__, str(e)[:60]))
        except Exception as e:  # noqa: BLE001
            check(False, "a huge tick: %s: %s" % (type(e).__name__, e))
    raises(lambda: P.vab_event_stream([dict(ev, tick=60 * 20 + 1)], v), ValueError,
           "a tick starting past MAX_STREAM_FRAMES refused")
    _w, rep, _t = P.vab_event_stream([dict(ev, tick=60 * 20)], v)
    check(rep[0]["start_frame"] == P.MAX_STREAM_FRAMES, "a tick starting exactly at the limit is taken")
    _w, rep, _t = P.vab_event_stream([dict(ev, tick=1)], v, rate=150)
    check(rep[0]["start_frame"] == 3, "start rounds half up in integers (1 tick at 150 Hz = 2.5 -> 3)")

    # R2-8. decode_sample validates offset
    data = P.encode_block([1] * 28, 12) + P.encode_block([2] * 28, 12, 0, P.FLAG_END)
    for off, what in ((-1, "negative"), (1.5, "fractional"), (len(data), "at the end"), ("0", "a str")):
        raises(lambda: P.decode_sample(data, off), ValueError, "decode_sample: %s offset refused" % what)
    check(P.decode_sample(data, 16)["samples"] == P.decode_sample(data[16:])["samples"], "decode_sample offset 16")
    raises(lambda: P.decode_sample(data, 0, -16), ValueError, "decode_sample: negative size refused")

    # R2-9. render_tone: base validated, explicit pitch clamped like the computed one and reported
    for base, what in ((-1, "negative"), (1.5, "fractional"), (P.RAM_SIZE, "512 KiB"),
                       (P.RAM_SIZE - 16, "too high for the VB")):
        raises(lambda: P.render_tone(v, t0, 60, 100, base=base), ValueError, "render_tone: %s base refused" % what)
    for pitch, used in ((0x8000, 0x3FFF), (0, 1), (-5, 1), (0x1000, 0x1000)):
        r = P.render_tone(v, t0, 60, 100, pitch=pitch, max_frames=200)
        check(r.pitch == used, "render_tone pitch=%d plays and reports %04X (%04X)" % (pitch, used, r.pitch))

    # R2-10. host helpers raise ValueError, never KeyError / TypeError
    def value_error(fn, what):
        try:
            fn()
        except ValueError as e:
            check(True, "%s: ValueError (%s)" % (what, e))
        except Exception as e:  # noqa: BLE001
            check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        else:
            check(False, what + " (no error)")
    pcm = bytes(400)
    value_error(lambda: P.effect_banks("SE_X", [dict(cue="SE_X_1")]), "effect_banks: clip without pcm")
    value_error(lambda: P.effect_banks("SE_X", [dict(pcm=pcm)]), "effect_banks: clip without cue")
    value_error(lambda: P.effect_banks("SE_X", [dict(cue="SE_X_1", pcm=400)]), "effect_banks: pcm an int")
    value_error(lambda: P.effect_banks("SE_X", ["SE_X_1"]), "effect_banks: clip not a dict")
    tone_pcm = P.render_tone(v, t1, 72, 500).pcm + bytes(4 * 20000)
    value_error(lambda: P.trim_render(tone_pcm, rate=44100.5), "trim_render: fractional rate")
    value_error(lambda: P.trim_render(tone_pcm, rate=0), "trim_render: rate 0")
    check(P.trim_render(tone_pcm, rate=44100.0) == P.trim_render(tone_pcm), "trim_render: rate 44100.0 is taken")
    spu = P.Spu()
    value_error(lambda: spu.read(1.5), "Spu.read: fractional register")
    value_error(lambda: spu.read("x"), "Spu.read: str register")
    value_error(lambda: spu.run(1.5), "Spu.run: fractional cycles")
    value_error(lambda: spu.run(None), "Spu.run: None")
    check(len(spu.run(10.0)) == 20, "Spu.run: whole-number float cycles taken")
    value_error(lambda: P.render_stream(dc_ram(), None, 100), "render_stream: writes None")
    value_error(lambda: P.render_stream(dc_ram(), dc_writes(), -1), "render_stream: negative end")
    check(P.render_stream(dc_ram(), dc_writes(), 0) == b"", "render_stream: end 0 gives no frames")
    value_error(lambda: P.parse_vab(5), "parse_vab: an int header (bytes(5) would allocate)")
    value_error(lambda: P.parse_vab(vh, 10 ** 9), "parse_vab: an int body")
    value_error(lambda: P.Spu().write_ram(0, 10 ** 9), "Spu.write_ram: an int")
    value_error(lambda: P.Spu(5), "Spu: an int RAM image")
    value_error(lambda: P.vab_ram(vb, base=-16), "vab_ram: negative base")

    # R2-11. VAG 0 placeholder tones: parsed (no sample), render_tone refuses them, the event stream skips them
    zh, zb = vab_with_vag(0)
    z = P.parse_vab(zh, zb)
    zt0, zt1 = z.programs[5].tones
    check(zt0.vag == 0 and not zt0.has_sample and zt1.has_sample, "a tone with VAG 0 parses as a placeholder")
    raises(lambda: P.render_tone(z, zt0, 60, 100), P.VabError, "render_tone on a VAG 0 tone: VabError")
    _w, rep, _t = P.vab_event_stream([ev], z)
    check([(x["tone"], x["voice"]) for x in rep] == [(1, 1)], "vab_event_stream skips the VAG 0 tone (%s)"
          % [(x["tone"], x["voice"]) for x in rep])

    # R2-12. voice numbering as documented: group g, tone j -> voice g * tones_per_event + j
    _w, rep, _t = P.vab_event_stream([ev, dict(ev, volume=64)], v, pairs=2, tones_per_event=3)
    check([x["voice"] for x in rep] == [0, 1, 3, 4], "3 tones per event: the second group starts at voice 3 (%s)"
          % [x["voice"] for x in rep])


# ------------------------------------------------------------------------------------------------ speed

def test_speed():
    ram = dc_ram()
    spu = P.Spu(ram)
    for v in range(8):
        voice_setup(spu, voice=v, pitch=0x1000 + v * 0x123)
    spu.write(P.R_KON0, 0xFF)
    t0 = time.perf_counter()
    spu.run(P.RATE * 2)
    dt = time.perf_counter() - t0
    print("     (speed: 8 voices x 2 s in %.2f s = %.1f voice-seconds per second)" % (dt, 16 / dt))
    check(dt < 60, "8 voices x 2 s renders in under a minute")


# ------------------------------------------------------------------------------------------------ the player's disc

def test_disc():
    chd = os.path.join(ROOT, "Castlevania - Symphony of the Night (USA).chd")
    if not os.path.isfile(chd):
        print("skip SotN smoke test (no SotN USA .chd in the repo root)")
        return
    from hodlib import dumps
    disc = dumps.Ps1Disc(chd)
    try:
        exe = disc.read_file("SLUS_000.67")
        load = struct.unpack_from("<I", exe, 0x18)[0]
        table = struct.unpack_from("<193H", exe, 0x800 + 0x80033860 - load)
        check(tuple(table) == P.PITCH_TABLE, "the disc's SDK pitch table equals PITCH_TABLE")
        for name in ("SD_FAIRY", "SD_DEVIL", "SD_SWORD"):
            vh, vb = disc.read_file("SERVANT/%s.VH" % name), disc.read_file("SERVANT/%s.VB" % name)
            v = P.parse_vab(vh, vb)
            end = max(o + s for o, s in v.vags.values())
            check(end == len(vb), "%s: %d programs, %d samples, sizes cover the whole VB (%d bytes)"
                  % (name, len(v.programs), len(v.vags), len(vb)))
        dra = disc.read_file("DRA.BIN")              # bank 0: header at +0x1107C, body at +0x9B6A0
        v = P.parse_vab(dra[0x1107C:0x9B6A0], dra[0x9B6A0:])
        end = max(o + s for o, s in v.vags.values())
        tones = sum(len(p.tones) for p in v.programs.values())
        holes = sum(1 for p in v.programs.values() for t in p.tones if not t.has_sample)
        check(len(v.programs) > 0 and end <= len(dra) - 0x9B6A0 and P.VAB_BASE + end <= P.RAM_SIZE,
              "DRA.BIN bank 0: %d programs, %d tones (%d placeholder), %d samples, 0x%X bytes of samples"
              % (len(v.programs), tones, holes, len(v.vags), end))
        vh, vb = disc.read_file("SERVANT/SD_FAIRY.VH"), disc.read_file("SERVANT/SD_FAIRY.VB")
        v = P.parse_vab(vh, vb)
        t = v.programs[1].tones[0]
        t0 = time.perf_counter()
        r = P.render_tone(v, t, t.center, P.RATE)
        dt = time.perf_counter() - t0
        print("     SD_FAIRY program 1 tone 0 (VAG %d, center %d fine %d, ADSR %04X/%04X), note %d, pitch %04X:"
              % (t.vag, t.center, t.fine, t.adsr1, t.adsr2, t.center, r.pitch))
        tr, frames, peak = P.trim_render(r.pcm + bytes(4 * P.RATE // 2))
        print("     peak %d, %d frames (%.3f s) after trimming, rendered in %.3f s, sha256 %s"
              % (peak, frames, frames / P.RATE, dt, hashlib.sha256(tr).hexdigest()[:16]))
        check(r.ended and 0 < peak < 32767, "SERVANT tone renders, ends by itself, does not clip")
        events = [dict(tick=0, prog=1, tone=0, note=t.center, volume=127)]
        w, rep, tail = P.vab_event_stream(events, v)
        t0 = time.perf_counter()
        pcm = P.render_stream(P.vab_ram(v.body), w, P.stream_end(tail))
        dt = time.perf_counter() - t0
        tr, frames, peak = P.trim_render(pcm)
        print("     as a CVHDmods-style event (2 tones): peak %d, %.3f s, rendered %.1f s of stream in %.3f s"
              % (peak, frames / P.RATE, P.stream_end(tail) / P.RATE, dt))
        check(0 < peak < 32767, "event render peaks below clipping")
    finally:
        disc.close()


def test_review_fixes_round3():
    l, r = P.voice_volumes(255, 64)
    check(l <= 0x3FFF and r <= 0x3FFF, "a volume above 127 stays within 3FFFh (no sweep bit)")
    check(P.voice_volumes(-5, 64) == (0, 0), "a negative volume is silent")
    raises(lambda: P._check_base(0x1004), ValueError, "an SPU RAM base that isn't a multiple of 8 refused")
    check(P._check_base(0x1010) == 0x1010, "an aligned base accepted")


def main():
    for t in (test_adpcm, test_envelope, test_voice_adsr, test_pitch, test_stream, test_reverb, test_vab,
              test_review_fixes, test_review_fixes_round2, test_review_fixes_round3, test_speed, test_disc):
        print("--", t.__name__)
        t()
    print()
    print("%d failure(s)" % len(FAILS) if FAILS else "all ok")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
