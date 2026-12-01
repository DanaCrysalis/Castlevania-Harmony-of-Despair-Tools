"""Tests for hodlib/ffmpegtools.py: finding ffmpeg, a set path, and the "Get ffmpeg" job end to end against a local
copy of the release zip's layout (file:// URL; nothing is downloaded). Needs an ffmpeg.exe here (the checkout's
toolchain, or one found the usual ways) to build that zip; skipped without one.

  .venv/Scripts/python.exe -I tools/hodlib/test_ffmpegtools.py
"""
import hashlib
import os
import shutil
import sys
import tempfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hodlib import ffmpegtools  # noqa: E402

ok = fails = 0


def check(cond, what):
    global ok, fails
    if cond:
        ok += 1
    else:
        fails += 1
        print("FAIL:", what)


def main():
    real = ffmpegtools.path()
    if not real:
        print("skipped: no ffmpeg.exe here to build the test zip from")
        return
    tmp = tempfile.mkdtemp(prefix="fftest_")
    keep = {k: getattr(ffmpegtools, k) for k in ("URL", "SIZE", "SHA256", "HOME", "SETTINGS", "OTHERS")}
    try:
        ffmpegtools.HOME = os.path.join(tmp, "tools", "ffmpeg")
        ffmpegtools.SETTINGS = os.path.join(tmp, "ffmpeg.json")
        ffmpegtools.OTHERS = []
        # set by hand: the exe, its folder, or its bin's parent; a wrong path is refused
        check(ffmpegtools.set_path(real)["how"] == "set", "a set path to ffmpeg.exe is used")
        check(ffmpegtools.set_path(os.path.dirname(real))["path"].lower() == real.lower(), "its folder works too")
        try:
            ffmpegtools.set_path(tmp)
            check(False, "a folder without ffmpeg.exe is refused")
        except ffmpegtools.FfmpegError:
            check(True, "")
        ffmpegtools.set_path("")
        try:
            ffmpegtools.start(False)
            check(False, "the job needs the page's question first")
        except ffmpegtools.FfmpegError:
            check(True, "")
        # the release zip's layout, served from a file:// URL
        z = os.path.join(tmp, "ffmpeg-test-essentials_build.zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zz:
            zz.write(real, "ffmpeg-test-essentials_build/bin/ffmpeg.exe")
            zz.writestr("ffmpeg-test-essentials_build/LICENSE", "GPL v3 (test)")
            zz.writestr("ffmpeg-test-essentials_build/README.txt", "readme")
        data = open(z, "rb").read()
        ffmpegtools.URL = "file:///" + z.replace("\\", "/")
        ffmpegtools.SIZE = len(data)
        ffmpegtools.SHA256 = hashlib.sha256(data).hexdigest()

        def run():
            ffmpegtools.start(True)
            for _ in range(600):
                j = ffmpegtools.job()
                if j["state"] != "running":
                    return j
                time.sleep(0.2)
            return ffmpegtools.job()
        j = run()
        check(j["state"] == "done", "the job finishes (%s)" % j)
        f = ffmpegtools.find()
        check(f["how"] == "tools" and os.path.isfile(os.path.join(ffmpegtools.HOME, "ffmpeg.exe")),
              "ffmpeg.exe lands in the tools' folder and is found (%s)" % f)
        check(os.path.isfile(os.path.join(ffmpegtools.HOME, "LICENSE.txt")), "its license comes along")
        check(sorted(os.listdir(ffmpegtools.HOME)) == ["LICENSE.txt", "ffmpeg.exe"], "nothing else is unpacked")
        # a download that is not the checked file: refused, and the copy already there stays
        ffmpegtools.SHA256 = "0" * 64
        j = run()
        check(j["state"] == "error" and "SHA-256" in j["error"], "a wrong checksum is refused (%s)" % j["error"])
        check(ffmpegtools.find()["how"] == "tools", "the working copy stays after a failed get")
        ffmpegtools.SHA256 = hashlib.sha256(data).hexdigest()
        ffmpegtools.SIZE = len(data) - 1
        j = run()
        check(j["state"] == "error" and "larger" in j["error"], "a download larger than expected stops (%s)" % j["error"])
        check(not os.path.exists(ffmpegtools.HOME + ".new") and not os.path.exists(ffmpegtools.HOME + ".old"),
              "no half-made folders are left")
    finally:
        for k, v in keep.items():
            setattr(ffmpegtools, k, v)
        shutil.rmtree(tmp, ignore_errors=True)
    print("ffmpeg tools: %d passed, %d failed" % (ok, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
