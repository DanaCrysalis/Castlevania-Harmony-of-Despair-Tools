"""Offline test of getting XACT (hodlib/xnatools.py): uses an XNAGS40_setup.exe already in work/xna/download
(nothing is downloaded), unpacks it into a temp folder, checks the manual path and a tampered download.

  .venv/Scripts/python.exe -I tools/hodlib/test_xnatools.py
"""
import os
import pathlib
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import xnatools  # noqa: E402

if not os.path.exists(os.path.join(ROOT, "work", "xna", "download", "XNAGS40_setup.exe")):
    print("skipped: no work/xna/download/XNAGS40_setup.exe")
    sys.exit(0)
tmp = tempfile.mkdtemp(prefix="xnatest_")
try:
    xnatools.URL = pathlib.Path(ROOT, "work", "xna", "download", "XNAGS40_setup.exe").as_uri()
    xnatools.HOME = os.path.join(tmp, "xna")
    xnatools.SETTINGS = os.path.join(tmp, "xna.json")
    xnatools.INSTALLED = []
    print("before:", xnatools.find()["found"])
    try:
        xnatools.start(False)
        print("FAIL: started without agreement")
    except xnatools.XnaError:
        print("refused without agreement: ok")
    xnatools.start(True)
    for _ in range(300):
        j = xnatools.job()
        if j["state"] != "running":
            break
        time.sleep(0.5)
    print("job:", j)
    f = xnatools.find()
    print("after:", f["found"], f["how"], os.path.basename(f["build"]), bool(f["gui"]))
    print("files:", sorted(os.listdir(f["folder"])) if f["found"] else None)
    # XACT builds an XMA music track (the loop from the WAV's 'smpl' chunk) through xmatracks.encode
    from hodlib import music, xmatracks, xact
    import numpy as np
    old_root = music.ROOT
    music.ROOT = os.path.join(tmp, "music")
    try:
        os.makedirs(music.ROOT)
        rate = 48000
        n = np.arange(rate * 6)
        pcm = (np.stack([np.sin(2 * np.pi * 440 * n / rate), np.sin(2 * np.pi * 660 * n / rate)], 1) * 12000).astype("<i2")
        wav = os.path.join(tmp, "tone.wav")
        xmatracks._wav_with_loop(pcm, rate, wav)
        t = xmatracks.encode(open(wav, "rb").read(), "tone.wav", "XACT tone", loop=True, loop_start=1.0, loop_end=5.0)
        e = xact.read_wavebank(open(os.path.join(music.ROOT, t["cue"] + ".xwb"), "rb").read()).entries[0]
        print("xact encode:", t["codec"], e.fmt.tag == xact.TAG_XMA, "loop %.2f-%.2f s" % (e.loop_start / rate, (e.loop_start + e.loop_length) / rate),
              "source", t["source"])
        if not (t["codec"] == "XMA" and e.fmt.tag == xact.TAG_XMA and abs(e.loop_length - 4 * rate) < 256):
            print("FAIL: XACT did not build the XMA track as asked")
    finally:
        music.ROOT = old_root
    # a manual path: the folder, the exe, or a wrong one
    print("set folder:", xnatools.set_path(f["folder"])["how"])
    print("set exe:", xnatools.set_path(os.path.join(f["folder"], "XactBld3.exe"))["how"])
    try:
        xnatools.set_path(tmp)
        print("FAIL: wrong folder taken")
    except xnatools.XnaError as e:
        print("wrong folder refused:", str(e)[:60])
    # a tampered download is refused
    bad = os.path.join(tmp, "bad.exe")
    open(bad, "wb").write(b"MZ" + b"\0" * 1000)
    xnatools.URL = pathlib.Path(bad).as_uri()
    shutil.rmtree(xnatools.HOME)
    xnatools.start(True)
    for _ in range(60):
        j = xnatools.job()
        if j["state"] != "running":
            break
        time.sleep(0.2)
    print("tampered:", j["state"], j["error"][:70])
finally:
    shutil.rmtree(tmp, ignore_errors=True)
