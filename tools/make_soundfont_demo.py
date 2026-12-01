"""Write toolchain/soundfonts/demo_castle.mid: a ~25 s original test tune for auditioning SoundFonts.

Organ melody, strings, harpsichord arpeggios, bass and drums over a D-minor progression, so one listen
covers the instrument families game music leans on.
"""
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "toolchain", "soundfonts", "demo_castle.mid")
TPQ = 480                                   # ticks per quarter note
BAR = TPQ * 4
CHORDS = [(50, 53, 57), (46, 50, 53), (48, 52, 55), (45, 49, 52)] * 2   # Dm  Bb  C  A
MELODY = [(74, 2), (72, 1), (70, 1), (69, 2), (67, 2), (65, 1), (67, 1), (69, 2), (70, 2), (69, 4),
          (77, 2), (76, 1), (74, 1), (73, 2), (74, 2), (76, 1), (77, 1), (76, 2), (73, 2), (74, 4)]


def vlq(n):
    out = [n & 0x7F]
    while n > 0x7F:
        n >>= 7
        out.insert(0, (n & 0x7F) | 0x80)
    return bytes(out)


def track(events):
    """events: (tick, bytes) -> MTrk chunk with delta times, sorted, plus end of track."""
    data, last = b"", 0
    for t, ev in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80)):
        data += vlq(t - last) + ev
        last = t
    data += vlq(0) + b"\xFF\x2F\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + data


def note(ch, t, key, dur, vel=96):
    return [(t, bytes([0x90 | ch, key, vel])), (t + dur, bytes([0x80 | ch, key, 0]))]


def main():
    tempo = [(0, b"\xFF\x51\x03" + (60_000_000 // 132).to_bytes(3, "big")), (0, b"\xFF\x58\x04\x04\x02\x18\x08")]
    organ, strings, harp, bass, drums = ([(0, bytes([0xC0 | ch, prog]))] for ch, prog in
                                         ((0, 19), (1, 48), (2, 6), (3, 33), (9, 0)))
    t = 0
    for key, beats in MELODY:
        organ += note(0, t, key, beats * TPQ - 30, 100)
        t += beats * TPQ
    for i, chord in enumerate(CHORDS):
        b0 = i * BAR
        for k in chord:
            strings += note(1, b0, k + 12, BAR - 20, 70)
        for s in range(8):                 # eighth-note arpeggio
            harp += note(2, b0 + s * TPQ // 2, chord[s % 3] + 24, TPQ // 2 - 10, 72)
        for q in range(4):
            bass += note(3, b0 + q * TPQ, chord[0] - 12 + (7 if q == 2 else 0), TPQ - 40, 100)
        for q in range(4):
            drums += note(9, b0 + q * TPQ, 36 if q % 2 == 0 else 38, 100, 100)    # kick / snare
            drums += note(9, b0 + q * TPQ, 42, 60, 60)                            # closed hat
            drums += note(9, b0 + q * TPQ + TPQ // 2, 42, 60, 45)
    drums += note(9, 0, 49, 400, 110)                                           # crash
    tracks = [track(tempo), track(organ), track(strings), track(harp), track(bass), track(drums)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TPQ) + b"".join(tracks))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
