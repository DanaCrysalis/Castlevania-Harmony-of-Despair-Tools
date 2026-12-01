"""The clone kit: what an install made by Wrexxial's setup needs to build cloned enemy modules (hodlib/enemymodule.py).

A clone's module is compiled exactly like the game's own DLL modules, so it needs the same SDK as the game's
rexruntime.dll (rexglue codegen, headers, rexruntime.lib and its libraries), the same compiler (clang 20, lld-link) and
the same compile and link commands (the game's build.ninja). The development checkout has all of them in
recomps/wrexxial; a player's install has none: Wrexxial's setup builds the game in <install>\\.setup and removes the
build afterwards. The kit gets them the way that setup does (HarmonyRecomp/installer/Installer.cs):

  1. the game's release tag, from its exe (hodmod.RELEASE_TAG_RE: "v0.6.0"). A source build has none: one these tools
     know by its hash (hodmod.KNOWN_BUILDS "wrexxial-v0.6.0-2d977c2", made from that release's sources) takes that
     release's tag; any other is refused (its clones are built from its checkout). Only the releases these tools know
     (KNOWN_ASSETS) get a kit: an older tag is told to update the game with Wrexxial's setup, a newer one to update
     the tools (version_advice);
  2. the two release assets of that tag from github.com/Wrexxial/HarmonyRecomp: harmonyrecomp-package.zip (python,
     the game's sources with scripts/build.py, the prebuilt SDK) and harmonyrecomp-toolchain.zip (llvm, cmake, ninja).
     Their URL, size and SHA-256 are built in (KNOWN_ASSETS): nothing asks GitHub's API. A copy already on this PC (the
     files the setup kept in <install>\\.setup\\downloads, or ours) is used only when its size and SHA-256 are the
     built-in ones (also our partial download once it is complete: nothing is left to fetch, so nothing is asked);
     else each is downloaded only after the page asked, and checked against them. Ours are kept per release
     (work\\clonekit\\downloads\\harmonyrecomp-package.v0.6.0.zip and its .ok: kept_path), so two releases' zips never
     share a file; one kept by older tools under the asset's own name is renamed so when its SHA-256 is a known
     release's (migrate_downloads: when a setup starts and when a kit is removed, never while the page only looks:
     until then it is read under its old name);
  3. Microsoft's C++ headers and libraries: an installed Visual Studio 2022 or newer (C++ tools 14.44 or newer, what
     the prebuilt SDK needs, and a Windows 10/11 SDK, as portable_msvc.py --detect asks), else the components the setup
     kept (<install>\\.setup\\msvc\\env.json), else ours, else the package's scripts/portable_msvc.py downloads them,
     only after the player accepted Microsoft's license in the page (its link is built in: nothing contacts Microsoft
     before that yes, and only with room for them: MSVC_NEED). The script takes the license from Microsoft's live
     Visual Studio channel, so after the yes (only then: it contacts Microsoft) its --license is run first, and when
     that link is not the one the player accepted, the page asks again with the new link before --accept-license.
     env.json names its folders by absolute paths: after a move they are read from where it is now;
  4. the package's scripts/build.py, run with the package's own python and the toolchain on PATH as the setup runs
     it, with --codegen-only, then the CMake configure step build.py runs next (same preset, prefix and version). That
     gives the game's build.ninja without compiling the game (no DLC and no title update are needed: every DLL module
     gets the same compile and link commands, so a base-game module such as dllAlucard serves as the reference);
  5. pruning to what the module build replays (the SDK, the compiler and lld-link with clang's own headers, the
     game's codegen config, build.ninja and rules.ninja), recorded in kit.json with the sizes;
  6. the check against the game in use: the same tag, and the kit's rexruntime.dll the game's own (same time stamp)
     or one with the same exported functions (enemymodule checks each module's imports after the build too).

A finished kit is checked each time it is used (health): it must still match the game, its own files must still be
there (the SDK's libraries and the headers every module includes, rules.ninja, clang's headers...; its rexruntime.dll
readable, whole and the one kit.json's runtime_stamp names), and so must Microsoft's components. When those are gone
(Visual Studio uninstalled, the setup's .setup folder deleted, moved elsewhere), the setup offers Repair: Microsoft's
step again, with the release package's download script unpacked again from the package zip (the kit itself keeps no
python and no scripts). When a kit file is gone or damaged, Repair runs the kit's own steps again (unpack, configure,
prune) from the release zips kept on this PC. Only a game whose own rexruntime.dll doesn't fit the kit's is told to
reinstall the game.

The kit lives in <tools>\\work\\clonekit\\wrexxial-<tag> ("HoD Editor Files\\work\\clonekit" in a package). Every step can
be cancelled; running the setup again resumes after the last finished step. Any kit on this PC (also one for another
release, or with Dojutsu as the game) can be removed (pc_kits, remove), and Microsoft's components we downloaded go
with the last kit that uses them (msvc_users: also an unfinished one past Microsoft's step, or a setup running).
"""
import http.client
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile

from . import hodmod, library

ROOT = library.ROOT
KITS = os.path.join(ROOT, "work", "clonekit")
DOWNLOADS = os.path.join(KITS, "downloads")   # (shared by the kits: each file is named per release: kept_path)
MSVC_DIR = os.path.join(KITS, "msvc")         # (Microsoft's components, when there is no Visual Studio)
REPO = "Wrexxial/HarmonyRecomp"
PACKAGE = "harmonyrecomp-package.zip"
TOOLCHAIN = "harmonyrecomp-toolchain.zip"
ASSETS = (PACKAGE, TOOLCHAIN)
# The releases these tools know: what GitHub listed for their assets when the tools were checked with them (size,
# SHA-256). These values win: a file that doesn't match them is never used, and a release not listed gets no kit.
KNOWN_ASSETS = {
    "v0.6.0": {PACKAGE: (25338203, "75a7a4273cf7116baae15cb21ff99ce3194950316deebb4eb533296878587814"),
               TOOLCHAIN: (147199338, "8ecb630d076b29dba33147c29f9c973d73ced962a0ccbd0f235285d24df81a48")},
}
# The rexglue SDK version each release's manifest names (read from the kit's harmonyrecomp_manifest.toml when it is
# there; this is the fallback).
SDK_VERSIONS = {"v0.6.0": "0.8.0.0"}
TAG_RE = re.compile(r"^v\d{1,3}\.\d{1,3}\.\d{1,3}\Z")
PRESET = "win-amd64-release"
CONFIG = "Release"
KIT_VERSION = 1
MIN_MSVC = (14, 44)        # (portable_msvc.py: the oldest C++ tools that link with the prebuilt SDK)
# Microsoft's components portable_msvc.py downloads: "roughly 300-500 MB" of packages (its docstring), unpacked into
# about 1.3 GB (measured: the C++ headers, runtime and import libraries, the x64 host tools of that package and the
# Windows SDK's headers and x64 libraries; env.json names only the include and lib folders, but the script keeps all it
# unpacked, as Wrexxial's setup does). It deletes its downloads only at the end, so both are on disk for a while.
MSVC_DOWNLOAD_MB = 500
MSVC_MB = 1300
MSVC_NEED = (MSVC_MB + MSVC_DOWNLOAD_MB + 512) << 20   # (free space before portable_msvc.py runs: both, and a margin)
KIT_MB = 230               # (what a kit keeps: kit.json's after_prune for v0.6.0 is 227 MB)
# (the release zips a kit is made from, kept in work\clonekit\downloads for Repair: about 170 MB for v0.6.0, in
# decimal MB rounded to 10 as the guide and the CHANGELOG say it)
ZIPS_MB = max(int(round(sum(v[0] for v in a.values()) / 1e6, -1)) for a in KNOWN_ASSETS.values())
LICENSE_STEP = "msvc-license"
# Microsoft's license for what portable_msvc.py downloads: the one Visual Studio 2022's release channel named for the
# Build Tools (en-us) when the tools were checked, which is what that script prints for --license. Built in, so the
# question never contacts Microsoft: portable_msvc.py runs only after the player said yes. The script reads the license
# from the live channel when it runs, so _portable_msvc compares that link with the accepted one before it downloads
# (license_step: a yes is to one link).
LICENSE_URL = "https://go.microsoft.com/fwlink/?LinkId=2179911"
# Free space a full setup (or a Repair that makes the kit again) needs, checked once before its first question: the
# release zips (~0.17 GB), the unpacked tools (~0.5 GB), the base game's codegen (~0.2 GB) and the configure step: 3 GB
# is ample; with Microsoft's components to download, MSVC_NEED more (5.3 GB in all). A Repair of Microsoft's
# components alone needs MSVC_NEED and the package zip when it is not on this PC (setup_need).
NEED_FREE = 3 << 30
REPAIR_HINT = "open Set up clone building… in the Enemy Maker and press Repair"
RESUME_HINT = "open Set up clone building… in the Enemy Maker and press Resume"
MSVC_TEXT = "a %d-%d MB download, about %.1f GB on disk once unpacked" % (300, MSVC_DOWNLOAD_MB, MSVC_MB / 1000)
MSVC_SIZE = "%d-%d MB download, %.1f GB on disk" % (300, MSVC_DOWNLOAD_MB, MSVC_MB / 1000)   # (the step's size)
# The SDK headers every clone module's generated code includes (its *_init.h and *_recomp.*.cpp), relative to the kit's
# package/sdk/include (Tracy.hpp is reached through -isystem sdk/include/tracy). health() checks they are there.
SDK_HEADERS = ("rex/ppc.h", "rex/perf/counter.h", "rex/thread/mutex.h", "rex/system/mmio_handler.h",
               "rex/system/function_dispatcher.h", "rex/logging.h", "rex/image_info.h", "rex/chrono/clock.h",
               "tracy/tracy/Tracy.hpp")
MSVC_MARK = ".uses-msvc"   # (in a kit folder whose setup uses Microsoft's components without Visual Studio)


class KitError(RuntimeError):
    pass


class Cancelled(KitError):
    pass


class NeedsConsent(KitError):
    """The setup stopped before a step the player has to allow (a download or Microsoft's license)."""
    def __init__(self, ask):
        super().__init__(ask["question"])
        self.ask = ask


class NotPlaced(KitError):
    """A finished, checked download could not take its place (the file there is held by another program, say): the
    download is kept, and Resume tries the rename again; it is never a reason to ask for the download again."""


def known_tags():
    return sorted(KNOWN_ASSETS)


def _known_text():
    return "Wrexxial " + ", ".join(known_tags())


def _ver(tag):
    return tuple(int(x) for x in tag[1:].split("."))


def version_advice(tag):
    """Why a Wrexxial release these tools don't know gets no kit, and what to do: an older game is updated with
    Wrexxial's setup, a newer one needs newer tools."""
    known = sorted(KNOWN_ASSETS, key=_ver)
    if _ver(tag) < _ver(known[0]):
        return ("the game is Wrexxial's %s: this version of the tools needs Wrexxial %s to build clones: update the game "
                "with Wrexxial's setup" % (tag, " or ".join(known)))
    return ("the game is Wrexxial's %s, but this version of the tools knows %s only: update the tools to build clones "
            "for it" % (tag, _known_text()))


# ------------------------------------------------------------------------------------------------ the game in use
def game_info(exe=None):
    """{"exe", "family", "tag", "build", "runtime", "game_data", "why"} of the game the tools are set to ("why": why
    the kit can't serve it, '' when it can). Never raises: a damaged exe is a "why"."""
    exe = exe if exe is not None else library.PATHS.get("exe")
    out = {"exe": exe, "family": None, "tag": None, "build": None, "runtime": None, "game_data": None, "why": ""}
    if not exe or not os.path.isfile(exe):
        out["why"] = "the game's harmonyrecomp.exe was not found"
        return out
    try:
        e = hodmod.Exe(exe)
        data = e.data
    except Exception as ex:  # noqa: BLE001  (pefile.PEFormatError and any other parse error: a damaged exe)
        out["why"] = "the game's exe can't be read (%s)" % ex
        return out
    out["family"], out["build"] = e.family, e.build
    tags = sorted({m.group(1).decode() for m in hodmod.RELEASE_TAG_RE.finditer(data)})
    known = re.match(r"^wrexxial-(v\d{1,3}\.\d{1,3}\.\d{1,3})-[0-9a-f]{7,}\Z", e.build or "")
    if not tags and known:   # (a source build these tools know by its hash: made from that release's sources)
        tags = [known.group(1)]
    rt = os.path.join(os.path.dirname(exe), "rexruntime.dll")
    out["runtime"] = rt if os.path.isfile(rt) else None
    try:
        out["game_data"] = hodmod._wrexxial_game_data(exe)
    except Exception:  # noqa: BLE001
        out["game_data"] = None
    if e.family != "wrexxial":
        out["why"] = ("the kit is for Wrexxial's HarmonyRecomp; Dojutsu's release has no build files to make one from "
                      "(its clones are built from a checkout of its sources)")
    elif len(tags) != 1 or not TAG_RE.match(tags[0]):
        out["why"] = ("this Wrexxial build has no release tag (a build from source): build its clones from its source "
                      "checkout instead (recomps/wrexxial next to these tools)")
    else:
        out["tag"] = tags[0]
        if out["tag"] not in KNOWN_ASSETS:
            out["why"] = version_advice(out["tag"])
        elif not out["runtime"]:
            out["why"] = "rexruntime.dll is missing next to the game's exe"
        elif not out["game_data"]:
            out["why"] = "the game's data (assets\\default.xex) was not found"
    return out


def kit_dir(tag):
    if not TAG_RE.match(tag or ""):
        raise KitError("bad release tag %r" % (tag,))
    return os.path.join(KITS, "wrexxial-" + tag)


def load_kit(tag):
    """kit.json of the finished kit for `tag` (None when there is none, or kit.json is damaged). Its files are not
    looked at here: a finished kit that lost some (codegen, the compiler, the runtime, build.ninja, the entry config...)
    is still a kit, which health() (kit_missing) sends to Repair, never a kit that is "not set up"."""
    try:
        d = kit_dir(tag)
        with open(os.path.join(d, "kit.json"), encoding="utf-8") as f:
            k = json.load(f)
    except (OSError, ValueError, KitError):
        return None
    if not isinstance(k, dict) or k.get("version") != KIT_VERSION or k.get("tag") != tag:
        return None
    for key in ("codegen", "compiler", "build_ninja", "entry_config", "runtime_dll", "build_dir", "toolchain"):
        if not isinstance(k.get(key), str) or not k[key]:
            return None
    k["dir"] = d
    return k


def kit_mb(kit, key="after_prune"):
    """A size from kit.json in MB (0 when it isn't recorded)."""
    try:
        return round(int((kit.get("sizes") or {}).get(key) or 0) / 1048576)
    except (TypeError, ValueError, AttributeError):
        return 0


def sdk_version(kit):
    """The rexglue SDK version the kit's release names (its harmonyrecomp_manifest.toml), else the built-in one."""
    try:
        with open(os.path.join(kit["dir"], "package", "src", "harmonyrecomp_manifest.toml"), encoding="utf-8") as f:
            m = re.search(r'^\s*sdk_version\s*=\s*"([0-9][0-9.]{0,30})"', f.read(), re.M)
        if m:
            return m.group(1)
    except (OSError, KeyError, TypeError):
        pass
    return SDK_VERSIONS.get(kit.get("tag")) if isinstance(kit, dict) else None


# ------------------------------------------------------------------------------------------------ runtime checks
_EXPORTS = {}


def _exports(path):
    from . import enemymodule
    st = os.stat(path)
    key = (os.path.normcase(os.path.abspath(path)), st.st_size, st.st_mtime_ns)
    if key not in _EXPORTS:
        _EXPORTS[key] = enemymodule.export_names(path)
    return _EXPORTS[key]


def _pe_header(path):
    """(time stamp, SizeOfImage, end of the last section's data) of a PE file's headers. Raises ValueError (not a PE
    file), struct.error (cut off in its headers) or OSError."""
    with open(path, "rb") as f:
        b = f.read(4096)
    if b[:2] != b"MZ":
        raise ValueError("not a PE file")
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    if len(b) < min(pe + 264, 4096):
        raise ValueError("cut off in its headers")
    if b[pe:pe + 4] != b"PE\0\0":
        raise ValueError("not a PE file")
    nsec, opt = struct.unpack_from("<H", b, pe + 6)[0], struct.unpack_from("<H", b, pe + 20)[0]
    end = 0
    for i in range(nsec):
        raw_size, raw_ptr = struct.unpack_from("<II", b, pe + 24 + opt + 40 * i + 16)
        end = max(end, raw_ptr + raw_size)
    return struct.unpack_from("<I", b, pe + 8)[0], struct.unpack_from("<I", b, pe + 24 + 56)[0], end


def runtime_stamp(path):
    """(time stamp, SizeOfImage) of a rexruntime.dll (raises ValueError, struct.error or OSError for a damaged one)."""
    return _pe_header(path)[:2]


def kit_runtime(kit):
    """The path of the kit's own rexruntime.dll."""
    return os.path.join(kit["dir"], *str(kit.get("runtime_dll") or "package/sdk/bin/rexruntime.dll").split("/"))


def kit_runtime_fault(kit):
    """What is wrong with the kit's own rexruntime.dll ('' when nothing): missing, unreadable, cut off, or another file
    than the one the kit was made with (kit.json's runtime_stamp, and its size when recorded). A kit fault: Repair
    makes the kit again; the game is not to blame."""
    p = kit_runtime(kit)
    if not os.path.isfile(p):
        return "missing"
    try:
        stamp, image, end = _pe_header(p)
        size = os.path.getsize(p)
    except (OSError, ValueError, struct.error) as ex:
        return "can't be read (%s)" % (ex or type(ex).__name__)
    want = kit.get("runtime_stamp")
    if isinstance(want, list) and len(want) == 2 and tuple(want) != (stamp, image):
        return "is not the one the kit was made with (another time stamp or image size)"
    if isinstance(kit.get("runtime_bytes"), int) and size != kit["runtime_bytes"]:
        return "changed since the kit was made (%d bytes, it had %d)" % (size, kit["runtime_bytes"])
    if end > size:
        return "is cut off (%d of its %d bytes are there)" % (size, end)
    return ""


def match(kit, game):
    """Whether modules built with `kit` load in `game` (game_info): {"ok", "how", "why"}. "same": the game's
    rexruntime.dll is the kit's own (same time stamp and size: the setup copied it from the same SDK); "same-api": another
    build with the very same exported functions; else not ok. "kit": the kit's own runtime can't be read (a kit fault:
    Repair); "error": the game's can't (reinstall the game). Never raises (a damaged dll is a "why", naming the file)."""
    if not kit:
        return {"ok": False, "how": "none", "why": "no clone kit is set up"}
    if game.get("tag") != kit.get("tag"):
        return {"ok": False, "how": "tag", "why": "the clone kit is for Wrexxial's %s, the game in use is %s: open Set up "
                                                   "clone building… in the Enemy Maker to set it up for the game in use"
                                                   % (kit.get("tag"), game.get("tag") or "another build")}
    kr, gr = kit_runtime(kit), game.get("runtime") or ""

    def kit_fault(ex):
        return {"ok": False, "how": "kit", "why": "the clone kit's own rexruntime.dll (%s) can't be read (%s): %s" % (
            kr, ex or type(ex).__name__, REPAIR_HINT)}

    def game_fault(ex):
        return {"ok": False, "how": "error", "why": "the game's rexruntime.dll (%s) can't be read (%s): reinstall the game "
                                                     "with Wrexxial's setup" % (gr, ex or type(ex).__name__)}
    try:
        ks = runtime_stamp(kr)
    except Exception as ex:  # noqa: BLE001  (a short, missing or damaged file)
        return kit_fault(ex)
    try:
        gs = runtime_stamp(gr)
    except Exception as ex:  # noqa: BLE001
        return game_fault(ex)
    if ks == gs:
        return {"ok": True, "how": "same", "why": ""}
    try:
        want = _exports(kr)
    except Exception as ex:  # noqa: BLE001  (pefile.PEFormatError, a cut-off export table, ...)
        return kit_fault(ex)
    try:
        have = _exports(gr)
    except Exception as ex:  # noqa: BLE001
        return game_fault(ex)
    if have == want:
        return {"ok": True, "how": "same-api", "why": ""}
    return {"ok": False, "how": "runtime",
            "why": "the game's rexruntime.dll is not the one of Wrexxial's %s release (%d of the release's functions are "
                   "missing in it, %d of the game's are not in the release): modules built with this kit would not load in "
                   "this game. Reinstall the game with Wrexxial's setup for %s (or build its clones from its source checkout)"
                   % (kit["tag"], len(want - have), len(have - want), kit["tag"])}


def kit_missing(kit):
    """The kit's own files a module build reads that are gone or damaged (relative paths; [] when all are fine): the
    compiler, lld-link, codegen, the runtime (also when it is unreadable, cut off or another file than the kit's:
    kit_runtime_fault), the SDK's libraries the link names and the headers every module includes (SDK_HEADERS),
    build.ninja and rules.ninja, the entry config and clang's own headers."""
    d = kit["dir"]
    files = [kit.get(k) for k in ("codegen", "compiler", "build_ninja", "entry_config")]
    files += list(kit.get("libs") or []) + ["toolchain/llvm/bin/lld-link.exe",
                                             "%s/CMakeFiles/rules.ninja" % kit.get("build_dir")]
    files += ["package/sdk/include/" + h for h in SDK_HEADERS]
    out = [f for f in files if not isinstance(f, str) or not os.path.isfile(os.path.join(d, *f.split("/")))]
    fault = kit_runtime_fault(kit)
    if fault:
        rel = str(kit.get("runtime_dll") or "package/sdk/bin/rexruntime.dll")
        out.insert(0, rel if fault == "missing" else "%s (%s)" % (rel, fault))
    clang = os.path.join(d, "toolchain", "llvm", "lib", "clang")
    try:
        heads = any(os.path.isfile(os.path.join(clang, v, "include", "immintrin.h")) for v in os.listdir(clang))
    except OSError:
        heads = False
    if not heads:
        out.append("toolchain/llvm/lib/clang/<version>/include")
    return [str(x) for x in out]


def health(kit, game):
    """Whether a finished kit can build modules for `game` now: {"ok", "match", "msvc", "missing", "rebuild", "repair",
    "why"}. "missing": the kit's own files that are gone or damaged, its own runtime too ("rebuild": setup() runs the
    kit's steps again from the kept release zips); "repair": those, or Microsoft's components, are gone (the Repair
    button). A game runtime that doesn't fit the kit's (or can't be read) wins over both: Repair can't fix that, so
    there is no Repair and the player is told to reinstall the game with Wrexxial's setup. Only a damaged runtime of
    the kit's own is still the kit's fault (it can't be compared fairly): Repair makes the kit again."""
    m = match(kit, game)
    ms = msvc_state(game)
    miss = kit_missing(kit) if kit else []
    if kit and m["how"] == "kit" and not any("rexruntime.dll" in x for x in miss):   # (its functions can't be read)
        miss.insert(0, "%s (%s)" % (kit.get("runtime_dll"), "its exported functions can't be read"))
    rt = str((kit or {}).get("runtime_dll") or "package/sdk/bin/rexruntime.dll")
    kit_rt_bad = any(x == rt or x.startswith(rt + " (") for x in miss)   # (the kit's own runtime: kit_missing, above)
    out = {"ok": m["ok"] and ms["ok"] and not miss, "match": m, "msvc": ms, "missing": miss, "rebuild": False,
           "repair": False, "why": ""}
    if m["how"] in ("none", "tag"):
        out["why"] = m["why"]
    elif m["how"] == "error" or (m["how"] == "runtime" and not kit_rt_bad):   # (the game's runtime: not the kit's to fix)
        out["why"] = m["why"]
    elif miss:
        out.update(repair=True, rebuild=True)
        out["why"] = ("%d of the clone kit's files are gone or damaged (%s%s): %s (it makes the kit again from the "
                      "release's files)" % (len(miss), ", ".join(miss[:3]), ", …" if len(miss) > 3 else "", REPAIR_HINT))
    elif not m["ok"]:
        out["why"] = m["why"]
    elif not ms["ok"]:
        out["repair"] = True
        out["why"] = "Microsoft's C++ headers and libraries the kit builds with are gone (%s): %s" % (ms["why"], REPAIR_HINT)
    return out


def for_game(exe=None):
    """(kit, game, why) for the game in use: the finished kit that can build its modules, or None and why not."""
    game = game_info(exe)
    if game["why"]:
        return None, game, game["why"]
    kit = load_kit(game["tag"])
    if not kit:
        return None, game, "clone building is not set up for Wrexxial's %s (Enemy Maker: Set up clone building…)" % game["tag"]
    h = health(kit, game)
    return (kit, game, "") if h["ok"] else (None, game, h["why"])


# ------------------------------------------------------------------------------------------------ helpers
def _size(path):
    try:
        if os.path.isfile(path):
            return os.path.getsize(path)
    except OSError:
        return 0
    total = 0
    for d, _, fs in os.walk(path):
        for f in fs:
            try:
                total += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return total


def _rmtree(path):
    """Delete a file or folder as far as it goes (a file another program holds stays: the caller looks)."""
    def retry(func, p, _exc):
        try:
            os.chmod(p, 0o666)
            func(p)
        except OSError:
            pass
    if os.path.isdir(path) and not os.path.islink(path):
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=retry)
        else:
            shutil.rmtree(path, onerror=retry)
    elif os.path.lexists(path):
        try:
            os.remove(path)
        except OSError:
            retry(os.remove, path, None)


def _free(path):
    p = path
    while p and not os.path.exists(p):
        p = os.path.dirname(p)
    try:
        return shutil.disk_usage(p or ROOT).free
    except OSError:
        return None


_HASHES = {}


def _hash_key(path):
    st = os.stat(path)
    return os.path.normcase(os.path.abspath(path)), st.st_size, st.st_mtime_ns


def _sha256(path, cancel=None):
    key = _hash_key(path)
    if key in _HASHES:
        return _HASHES[key]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            if cancel is not None and cancel.is_set():
                raise Cancelled("cancelled")
            h.update(b)
    _HASHES[key] = h.hexdigest()
    return _HASHES[key]


def _ok_tag(path):
    try:
        with open(path + ".ok", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def _zip_release(path):
    """release.txt inside a package zip (scripts/package_release.py writes the tag there), or None."""
    try:
        with zipfile.ZipFile(path) as z:
            return z.read("release.txt").decode("utf-8", "replace").strip()
    except (OSError, KeyError, zipfile.BadZipFile, ValueError):
        return None


def setup_folder(game):
    """<install>\\.setup of the game (where Wrexxial's setup keeps its downloads and Microsoft's components)."""
    return os.path.join(os.path.dirname(game["exe"]), ".setup") if game.get("exe") else None


def pinned(name, tag):
    """{"url", "size", "sha256"} of a release asset these tools know (None for any other)."""
    v = KNOWN_ASSETS.get(tag, {}).get(name)
    if not v:
        return None
    return {"url": "https://github.com/%s/releases/download/%s/%s" % (REPO, tag, name), "size": v[0], "sha256": v[1]}


def asset_ok(path, name, tag, cancel=None):
    """Whether the file is that release asset: the built-in size and SHA-256."""
    pin = pinned(name, tag)
    try:
        return bool(pin) and os.path.isfile(path) and os.path.getsize(path) == pin["size"] and \
            _sha256(path, cancel) == pin["sha256"]
    except OSError:
        return False


def kept_path(name, tag):
    """Our finished download of a release asset, kept for a Repair: named per release (harmonyrecomp-package.v0.6.0.zip,
    its mark harmonyrecomp-package.v0.6.0.zip.ok), so a second release's zip never overwrites the first one's."""
    stem, ext = os.path.splitext(name)
    return os.path.join(DOWNLOADS, "%s.%s%s" % (stem, tag, ext))


def _kept_name(n):
    """(asset, tag) of a file name kept_path gives, else None."""
    for a in ASSETS:
        stem, ext = os.path.splitext(a)
        if n.startswith(stem + ".") and n.endswith(ext) and len(n) > len(stem) + 1 + len(ext):
            t = n[len(stem) + 1:-len(ext)]
            if TAG_RE.match(t):
                return a, t
    return None


def migrate_downloads(cancel=None):
    """Older tools kept one file per asset for every release (work\\clonekit\\downloads\\harmonyrecomp-package.zip): such
    a zip whose size and SHA-256 are a known release's is renamed to that release's own name (kept_path, with its .ok),
    so the kit made from it keeps it for a Repair and nothing is downloaded again. When that release's file is there
    already and is whole, the old one is a copy of it and goes. Any other old file stays as it is (damaged or of no
    known release: download_release, unknown_downloads); a rename that fails (another program holds the file) leaves it
    where it is, still read there (find_asset), and is tried again next time. Cheap when there is nothing to do.
    It changes files (renames, deletes copies) and hashes up to ~170 MB, so it runs only when a setup starts (_setup)
    and when something is removed (remove, remove_unknown): never from plan() or anything a GET answers, which read an
    old-named file where it is (find_asset, download_release)."""
    for name in ASSETS:
        old = os.path.join(DOWNLOADS, name)
        try:
            if not os.path.isfile(old):
                continue
            size = os.path.getsize(old)
            for tag in sorted(KNOWN_ASSETS):
                pin = KNOWN_ASSETS[tag].get(name)
                if not pin or pin[0] != size or _sha256(old, cancel) != pin[1]:
                    continue
                new = kept_path(name, tag)
                if asset_ok(new, name, tag, cancel):
                    _rmtree(old)
                else:
                    os.replace(old, new)
                    _HASHES[_hash_key(new)] = pin[1]
                    with open(new + ".ok", "w", encoding="utf-8") as f:
                        f.write(tag)
                if os.path.lexists(old + ".ok") and not os.path.lexists(old):
                    os.remove(old + ".ok")
                break
        except OSError:
            pass


def find_asset(name, tag, game, cancel=None):
    """(path, skipped): a copy of a release asset already on this PC whose size and SHA-256 are the release's (the one
    the setup kept under the asset's own name, then ours: kept_path, or one older tools kept under the asset's name that
    migrate_downloads has not renamed yet), or None; `skipped`: copies there that are not (damaged, or another
    release's). Read-only: it renames nothing (plan() calls it)."""
    places = []
    sf = setup_folder(game or {})
    if sf:
        places.append(os.path.join(sf, "downloads", name))
    places += [kept_path(name, tag), os.path.join(DOWNLOADS, name)]
    skipped = []
    for p in places:
        if not os.path.isfile(p):
            continue
        if asset_ok(p, name, tag, cancel):
            return p, skipped
        skipped.append(p)
    return None, skipped


def local_asset(name, tag, game, cancel=None):
    """A copy of a release asset already on this PC that matches the release (see find_asset). None when there is none."""
    return find_asset(name, tag, game, cancel)[0]


def release_assets(tag, online=False):
    """{asset name: {"url", "size", "sha256"}} of the release `tag`: the built-in values (KNOWN_ASSETS), {} for a release
    these tools don't know. GitHub's API is not asked (`online` is ignored): the built-in values win, and every download
    is checked against them, so a file GitHub serves differently is refused rather than trusted."""
    return {n: pinned(n, tag) for n in ASSETS if pinned(n, tag)}


def part_path(name, tag, dest=None):
    """The partial download of an asset of release `tag` (one per release: another's is never resumed for it)."""
    dest = dest or DOWNLOADS
    return os.path.join(dest, "%s.%s.part" % (name, tag) if tag else name + ".part")


def complete_part(name, tag, cancel=None):
    """Our partial download of that asset when it is complete and its SHA-256 is the release's (nothing is left to
    fetch: setup() uses it without asking), else None."""
    pin, part = pinned(name, tag), part_path(name, tag)
    try:
        if pin and os.path.isfile(part) and os.path.getsize(part) == pin["size"] and _sha256(part, cancel) == pin["sha256"]:
            return part
    except OSError:
        pass
    return None


def same_release(path, name, tag):
    """Whether a copy that failed the SHA-256 check is that release's file, damaged (its size is the release's, or its
    .ok or the package's release.txt names that release), rather than another release's."""
    pin = pinned(name, tag)
    try:
        if pin and os.path.getsize(path) == pin["size"]:
            return True
    except OSError:
        return False
    if _kept_name(os.path.basename(path)) == (name, tag):   # (our file named for that release)
        return True
    if _ok_tag(path) is not None:
        return _ok_tag(path) == tag
    return name == PACKAGE and _zip_release(path) == tag


# ------------------------------------------------------------------------------------------------ Microsoft's components
_VS = {"t": 0, "v": None}


def _windows_sdk():
    """The Windows 10/11 SDK's folder when one is installed with its headers (what portable_msvc.py --detect asks), else
    None."""
    try:
        import winreg
        for view in (r"SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\Windows\v10.0", r"SOFTWARE\Microsoft\Microsoft SDKs\Windows\v10.0"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, view) as key:
                    folder = winreg.QueryValueEx(key, "InstallationFolder")[0]
            except OSError:
                continue
            inc = os.path.join(folder, "Include")
            if os.path.isdir(inc) and any(os.path.isfile(os.path.join(inc, v, "um", "Windows.h"))
                                          for v in os.listdir(inc) if v.startswith("10.")):
                return folder
    except (ImportError, OSError):
        pass
    return None


def vs_ok():
    """(folder, version) of an installed Visual Studio whose C++ tools the prebuilt SDK links with, with a Windows SDK,
    else (None, why). (Looked up at most every 10 s: the page asks often.)"""
    if _VS["v"] is not None and time.time() - _VS["t"] < 10:
        return _VS["v"]
    _VS["v"], _VS["t"] = _vs_ok(), time.time()
    return _VS["v"]


def _vs_ok():
    from . import enemymodule
    vs = enemymodule.find_vs()
    if not os.path.isfile(os.path.join(vs, "VC", "Auxiliary", "Build", "vcvars64.bat")):
        return None, "no Visual Studio C++ build tools"
    try:
        with open(os.path.join(vs, "VC", "Auxiliary", "Build", "Microsoft.VCToolsVersion.default.txt")) as f:
            ver = f.read().strip()
        parts = tuple(int(x) for x in ver.split(".")[:2])
    except (OSError, ValueError):
        return None, "Visual Studio's C++ tools version is unknown"
    if parts < MIN_MSVC:
        return None, "Visual Studio's C++ tools %s are older than %d.%d" % ((ver,) + MIN_MSVC)
    if not _windows_sdk():
        return None, "Visual Studio's C++ tools %s are installed, but no Windows 10/11 SDK" % ver
    return vs, ver


_MSVC_MARKERS = ("\\vc\\tools\\msvc\\", "\\windows kits\\")


def _relocate(path, root):
    """A folder env.json names, read from where env.json is now (root) when it was written in another place: the part
    from VC\\Tools\\MSVC or Windows Kits on (portable_msvc.py puts both right in its folder). None when it isn't there."""
    if os.path.isdir(path):
        return path
    low = path.replace("/", "\\").lower()
    for mk in _MSVC_MARKERS:
        i = low.find(mk)
        if i >= 0:
            p = os.path.join(root, path.replace("/", "\\")[i + 1:])
            if os.path.isdir(p):
                return p
    return None


def read_msvc_json(path):
    """{"INCLUDE", "LIB", "moved"} of an env.json portable_msvc.py wrote, with its folders where they are now; None when
    it can't be used (missing, damaged, a folder gone, or no C runtime / Windows headers and libraries in it)."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        inc, lib = d.get("INCLUDE"), d.get("LIB")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(inc, str) or not isinstance(lib, str):
        return None
    root = os.path.dirname(os.path.abspath(path))
    out = {}
    moved = False
    for k, v in (("INCLUDE", inc), ("LIB", lib)):
        dirs = []
        for x in (s for s in v.split(";") if s.strip()):
            r = _relocate(x, root)
            if not r:
                return None
            moved |= r != x
            dirs.append(r)
        if not dirs:
            return None
        out[k] = ";".join(dirs)
    if not any(os.path.isfile(os.path.join(x, "vcruntime.h")) for x in out["INCLUDE"].split(";")) or \
            not any(os.path.isfile(os.path.join(x, "kernel32.lib")) for x in out["LIB"].split(";")):
        return None
    out["moved"] = moved
    return out


def msvc_json(game=None):
    """Microsoft's components without Visual Studio: the env.json the setup kept, or ours, when it can be used (None
    when neither can)."""
    places = [os.path.join(MSVC_DIR, "env.json")]
    sf = setup_folder(game or {})
    if sf:
        places.insert(0, os.path.join(sf, "msvc", "env.json"))
    for p in places:
        if read_msvc_json(p):
            return p
    return None


def msvc_state(game=None):
    """Where Microsoft's C++ headers and libraries come from: {"ok", "kind" (visual-studio | portable | None),
    "source", "detail", "why"}."""
    vs, ver = vs_ok()
    if vs:
        return {"ok": True, "kind": "visual-studio", "source": vs, "why": "",
                "detail": "Visual Studio's C++ build tools %s and a Windows SDK are installed" % ver}
    mj = msvc_json(game)
    if mj:
        return {"ok": True, "kind": "portable", "source": mj, "why": "",
                "detail": "already downloaded (%s%s)" % (mj, ", moved since: read from where it is now" if read_msvc_json(mj)["moved"] else "")}
    return {"ok": False, "kind": None, "source": "", "detail": "",
            "why": "%s, and none downloaded, or they were moved or deleted" % ver}


def msvc_vars(game=None):
    """{"INCLUDE", "LIB"} of the downloaded components (msvc_json, read from where they are now), or None."""
    mj = msvc_json(game)
    j = read_msvc_json(mj) if mj else None
    return {"INCLUDE": j["INCLUDE"], "LIB": j["LIB"]} if j else None


def license_step(url):
    """The step a yes to Microsoft's license link `url` answers: LICENSE_STEP for the built-in link, else one named after
    that link's SHA-256 (a yes is to the link it was shown with, never to another)."""
    if url == LICENSE_URL:
        return LICENSE_STEP
    return "%s@%s" % (LICENSE_STEP, hashlib.sha256(url.encode("utf-8")).hexdigest()[:16])


def _license_ask(url=LICENSE_URL, accepted=None):
    """The license question: the built-in link before anything contacts Microsoft; `accepted`: the link the player said
    yes to, when Microsoft's servers name another one (`url`) now."""
    ask = {"step": license_step(url), "bytes": MSVC_DOWNLOAD_MB << 20, "disk_bytes": MSVC_MB << 20, "license_url": url,
           "source": "Microsoft's Visual Studio servers",
           "question": "Building modules needs Microsoft's C++ headers and libraries (%s, from Microsoft's Visual "
                       "Studio servers; no administrator rights needed; nothing is installed in Windows). They come under "
                       "Microsoft's Visual Studio 2022 Build Tools license (%s). Do you accept it? Nothing contacts "
                       "Microsoft before you do." % (MSVC_TEXT, url)}
    if accepted is not None:
        ask["question"] = ("Microsoft's Visual Studio servers now name another license for its C++ headers and libraries "
                           "(%s) than the one you accepted%s. Nothing was downloaded. Do you accept this license? The "
                           "download (%s) starts only after you do." % (
                               url, " (%s)" % accepted if accepted else "", MSVC_TEXT))
        ask["changed_from"] = accepted
    return ask


def _need_space(path, need, what):
    free = _free(path)
    if free is not None and free < need:
        raise KitError("not enough free disk space for %s (%.1f GB free, about %.1f GB needed): free some space on that "
                       "drive, then try again" % (what, free / 2 ** 30, need / 2 ** 30))


def setup_need(tag, game, msvc_ok, repair_msvc=False):
    """(bytes, what) of free space the setup needs, checked once before its first question: a full setup (or a Repair
    that makes the kit again) NEED_FREE, and MSVC_NEED more when Microsoft's components are to be downloaded; a Repair
    of Microsoft's components alone MSVC_NEED and the package zip when it is not on this PC."""
    if repair_msvc:
        pkg = find_asset(PACKAGE, tag, game)[0] or complete_part(PACKAGE, tag)
        pin = pinned(PACKAGE, tag)
        return (MSVC_NEED + (0 if pkg or not pin else pin["size"]),
                "Microsoft's C++ components (%s)%s" % (MSVC_TEXT, "" if pkg else " and the release package"))
    return (NEED_FREE + (0 if msvc_ok else MSVC_NEED),
            "the clone kit while it is made%s" % ("" if msvc_ok else ", with Microsoft's C++ components"))


# ------------------------------------------------------------------------------------------------ the plan
def _license_step(why):
    return {"id": LICENSE_STEP, "title": "Download Microsoft's C++ components", "state": "ask",
            "bytes": MSVC_DOWNLOAD_MB << 20, "disk_bytes": MSVC_MB << 20, "size_text": MSVC_SIZE,
            "source": "Microsoft's Visual Studio servers (the release's scripts/portable_msvc.py)",
            "license_url": LICENSE_URL,
            "detail": "%s; %s; you accept Microsoft's license for them first (%s); nothing contacts Microsoft before that"
                      % (why, MSVC_TEXT, LICENSE_URL)}


def _asset_step(name, tag, game, why_needed=""):
    have, skipped = find_asset(name, tag, game)
    if have:
        return {"id": name, "title": "Get %s" % name, "state": "done", "bytes": os.path.getsize(have), "source": have,
                "detail": "on this PC: %s (its SHA-256 is the release's)" % have}
    a = pinned(name, tag)
    part = part_path(name, tag)
    if complete_part(name, tag):
        return {"id": name, "title": "Get %s" % name, "state": "done", "bytes": a["size"], "source": part,
                "detail": "downloaded completely already (%s; its SHA-256 is the release's): used without asking, "
                          "nothing is fetched" % part}
    got = os.path.getsize(part) if os.path.isfile(part) else 0
    notes = []
    for p in skipped:
        notes.append("the copy in %s %s, so it is not used" % (p, "is damaged (it does not match the release's SHA-256)"
                                                                if same_release(p, name, tag) else "is another release's"))
    if got >= a["size"]:
        notes.append("the finished download on this PC does not match the release's SHA-256: it is downloaded again")
    elif got:
        notes.append("%d of %d MB downloaded already: it goes on from there" % (got >> 20, a["size"] >> 20))
    return {"id": name, "title": "Download %s" % name, "state": "ask", "bytes": a["size"], "source": a["url"],
            "partial": got,
            "detail": "; ".join(["from Wrexxial's official %s release on GitHub (checked against its built-in SHA-256)%s"
                                 % (tag, why_needed)] + notes)}


def download_release(path, name):
    """The release a finished download in DOWNLOADS belongs to: the tag in its name (kept_path), else (one older tools
    kept under the asset's own name) the tag its .ok names, else (no .ok: the tools stopped between the rename and the
    tag, or it was put there by hand) the release whose built-in size and SHA-256 it has (KNOWN_ASSETS); None when it
    belongs to none (an unknown file: pc_kits lists it on its own)."""
    kn = _kept_name(os.path.basename(path))
    if kn and kn[0] == name:
        return kn[1]
    t = _ok_tag(path)
    if t is not None:
        return t if TAG_RE.match(t) else None
    try:
        size = os.path.getsize(path)
        for tag in sorted(KNOWN_ASSETS):
            v = KNOWN_ASSETS[tag].get(name)
            if v and v[0] == size and _sha256(path) == v[1]:
                return tag
    except OSError:
        pass
    return None


def _ours(tag):
    """Bytes of our downloads for `tag` (finished, partial) in DOWNLOADS (one older tools kept under the asset's own
    name by its .ok, or unmarked, by its SHA-256)."""
    total = 0
    for name in ASSETS:
        k = kept_path(name, tag)
        if os.path.isfile(k):
            total += _size(k)
        p = os.path.join(DOWNLOADS, name)
        if os.path.isfile(p) and download_release(p, name) == tag:
            total += _size(p)
        q = part_path(name, tag)
        if os.path.isfile(q):
            total += _size(q)
    return total


def unknown_downloads():
    """Files in DOWNLOADS that belong to no release: a finished download without .ok whose size and SHA-256 are no
    known release's, and a partial download of older tools named without its release (<asset>.part). (Files named for
    a release, kept_path, belong to that release: pc_kits lists them under its tag.)"""
    out = []
    for name in ASSETS:
        p = os.path.join(DOWNLOADS, name)
        if os.path.isfile(p) and download_release(p, name) is None:
            out.append(p)
        q = part_path(name, "")
        if os.path.isfile(q):
            out.append(q)
    return out


def _kit_tags():
    """Tags of the kit folders on this PC (finished or not)."""
    out = []
    for n in (os.listdir(KITS) if os.path.isdir(KITS) else []):
        if n.startswith("wrexxial-") and TAG_RE.match(n[9:]) and os.path.isdir(os.path.join(KITS, n)):
            out.append(n[9:])
    return out


_ACTIVE = set()   # (the tags whose setup() runs now)


def msvc_users(exclude=None):
    """The kits that use Microsoft's components we downloaded (work\\clonekit\\msvc), but `exclude`'s: a finished kit
    (a kit.json, also one that lost files: its Repair goes on using them), an unfinished one whose setup got past
    Microsoft's step or is about to use them (its MSVC_MARK, or unpacked already: the unpack comes after the license
    and right before that step; its Resume would ask the license and download them again), and a setup running now.
    A folder Remove left behind (kit.json and the markers go first) is none."""
    out = []
    for t in _kit_tags():
        d = kit_dir(t)
        if t != exclude and any(os.path.isfile(os.path.join(d, *x.split("/"))) for x in
                                ("kit.json", MSVC_MARK, "package/.unpacked", "toolchain/.unpacked")):
            out.append(t)
    return out + sorted(t for t in _ACTIVE if t != exclude and t not in out)


def _other_kits(tag):
    """The kits other than `tag`'s that keep Microsoft's components we downloaded (msvc_users)."""
    return msvc_users(exclude=tag)


def pc_kits():
    """What clone building keeps on this PC, for every release (also one the game in use is not, or with Dojutsu as the
    game): ([{"tag", "size", "downloads", "ready", "repair", "unknown"}], msvc bytes, whether a kit uses them
    (msvc_users)). Our downloads are counted by the release their .ok or .part name says, an unmarked one by its
    SHA-256; files of no known release are one entry with "unknown" (tag None). "ready": a finished kit (kit.json);
    "repair": one that lost some of its files (kit_missing)."""
    tags = set(_kit_tags())
    for n in (os.listdir(DOWNLOADS) if os.path.isdir(DOWNLOADS) else []):
        kn = _kept_name(n)
        if kn and os.path.isfile(os.path.join(DOWNLOADS, n)):   # (a zip kept for its release: kept_path)
            tags.add(kn[1])
        for a in ASSETS:
            if n == a:
                t = download_release(os.path.join(DOWNLOADS, n), a)
                if t:
                    tags.add(t)
            elif n.startswith(a + ".") and n.endswith(".part") and TAG_RE.match(n[len(a) + 1:-5]):
                tags.add(n[len(a) + 1:-5])
    kits = []
    for t in sorted(tags, key=_ver):
        d = kit_dir(t)
        k = load_kit(t)
        kits.append({"tag": t, "size": _size(d) if os.path.isdir(d) else 0, "downloads": _ours(t), "ready": bool(k),
                     "repair": bool(k and kit_missing(k)), "unknown": False})
    unknown = unknown_downloads()
    if unknown:
        kits.append({"tag": None, "size": 0, "downloads": sum(_size(p) for p in unknown), "ready": False, "repair": False,
                     "unknown": True})
    return kits, (_size(MSVC_DIR) if os.path.isdir(MSVC_DIR) else 0), bool(msvc_users())


def plan(exe=None, online=False):
    """What setting up the kit for the game in use takes: {"game", "tag", "kit", "ready", "health", "match", "repair",
    "steps": [...], "free", "size", "downloads", "msvc_ours"}. Each step: {"id", "title", "state": done | todo | ask,
    "detail", "bytes", "source"}; "ask" steps need the player's yes (allow=[id]) before setup() does them. Nothing here
    goes online (`online` is ignored): the release's values are built in. "size": the kit folder's bytes, "downloads":
    our downloads of that release (finished or partial), "msvc_ours": Microsoft's components we downloaded, when
    removing this kit removes them too. "pc": the kits and downloads of other releases on this PC (pc_kits), "msvc_left":
    Microsoft's components we downloaded when no kit uses them (msvc_users: Remove offers them). "kit_mb", "zips_mb",
    "msvc_mb": what the kit, the release zips kept with it and Microsoft's components take (the page's text);
    "need_free": the free space the setup (or the Repair) checks before its first question (0 when nothing is to do)."""
    game = game_info(exe)
    out = {"game": {k: game[k] for k in ("family", "tag", "build", "why")}, "tag": game["tag"], "kit": None,
           "ready": False, "health": None, "match": None, "repair": False, "steps": [], "free": None, "size": 0,
           "downloads": 0, "msvc_ours": 0, "pc": [], "msvc_left": 0, "kit_mb": KIT_MB, "zips_mb": ZIPS_MB,
           "msvc_mb": MSVC_MB, "msvc_text": MSVC_TEXT, "need_free": 0}
    try:
        kits, ms_bytes, in_use = pc_kits()
    except (OSError, KitError):
        kits, ms_bytes, in_use = [], 0, True
    out["pc"] = [k for k in kits if game["why"] or k["tag"] != game["tag"]]
    out["msvc_left"] = ms_bytes if not in_use else 0
    if game["why"]:
        return out
    tag = game["tag"]
    d = kit_dir(tag)
    out["kit"] = d
    out["free"] = _free(d)
    out["size"] = _size(d) if os.path.isdir(d) else 0
    out["downloads"] = _ours(tag)
    out["msvc_ours"] = _size(MSVC_DIR) if os.path.isdir(MSVC_DIR) and not msvc_users(exclude=tag) else 0
    kit = load_kit(tag)
    steps = out["steps"]
    if kit:
        h = health(kit, game)
        out.update(ready=True, health=h, match=h["match"], repair=h["repair"], kit_mb=kit_mb(kit) or KIT_MB)
        if h.get("rebuild"):   # (a kit file is gone: the kit's own steps again, from the kept zips; listed below)
            kit = None
        elif h["repair"]:   # (only Microsoft's step again; its download script comes from the package zip)
            out["need_free"] = setup_need(tag, game, False, repair_msvc=True)[0]
            steps.append(_license_step(h["msvc"]["why"]))
            steps.append(_asset_step(PACKAGE, tag, game, " (its scripts/portable_msvc.py downloads Microsoft's components)"))
            steps.append({"id": "unpack", "title": "Unpack Microsoft's download script from the release package",
                          "state": "todo", "bytes": 0, "source": "", "detail": "about 40 MB, removed again afterwards"})
            steps.append({"id": "build", "title": "The kit itself", "state": "done", "bytes": 0, "source": "",
                          "detail": "built %s: kept as it is" % kit.get("made", "")})
            return out
    if kit:
        for name in ASSETS:
            steps.append({"id": name, "title": "Get %s" % name, "state": "done", "detail": "kit built", "bytes": 0, "source": ""})
        ms = h["msvc"]
        steps.append({"id": "msvc", "title": "Microsoft C++ components", "state": "done" if ms["ok"] else "todo",
                      "bytes": 0, "source": ms["source"], "detail": ms["detail"] or ms["why"]})
        for sid, title in (("unpack", "Unpack the build tools"), ("build", "Translate the game code and configure the build"),
                           ("prune", "Keep only what a module build needs")):
            steps.append({"id": sid, "title": title, "state": "done", "bytes": 0, "source": "", "detail": "kit built"})
        return out
    for name in ASSETS:
        steps.append(_asset_step(name, tag, game))
    ms = msvc_state(game)
    out["need_free"] = setup_need(tag, game, ms["ok"])[0]
    if ms["ok"]:
        steps.append({"id": "msvc", "title": "Microsoft C++ components", "state": "done", "bytes": 0,
                      "source": ms["source"], "detail": ms["detail"]})
    else:
        steps.append(_license_step(ms["why"]))
    steps.append({"id": "unpack", "title": "Unpack the build tools", "bytes": 0, "source": "",
                  "state": "done" if os.path.isfile(os.path.join(d, "toolchain", ".unpacked")) and
                  os.path.isfile(os.path.join(d, "package", ".unpacked")) else "todo",
                  "detail": "about 470 MB, into %s" % d})
    steps.append({"id": "build", "title": "Translate the game code and configure the build (scripts/build.py)", "bytes": 0,
                  "source": "", "state": "todo", "detail": "a few minutes; no DLC and no title update needed"})
    steps.append({"id": "prune", "title": "Keep only what a module build needs", "bytes": 0, "source": "",
                  "state": "todo", "detail": "about %d MB stay, and the release's two zips (about %d MB) are kept "
                                             "for a Repair" % (KIT_MB, ZIPS_MB)})
    if out["ready"]:   # (a kit file is gone: what is missing, and that the kit is made again)
        steps.insert(0, {"id": "kitfiles", "title": "The kit's own files", "state": "todo", "bytes": 0, "source": "",
                         "detail": out["health"]["why"].split(": open ")[0] + "; the kit's steps run again from the "
                                   "release's files (kept on this PC, or downloaded after asking)"})
    return out


# ------------------------------------------------------------------------------------------------ running a step
class Run:
    """One setup run: its log (the page polls it), cancel flag and the process being waited on."""
    def __init__(self, log=None):
        self.lines = []
        self.progress = ""
        self.cancel = threading.Event()
        self._proc = None
        self._log = log

    def log(self, msg):
        self.lines.append(msg)
        del self.lines[:-400]
        if self._log:
            self._log(msg)

    def check(self):
        if self.cancel.is_set():
            raise Cancelled("cancelled")

    def stop(self):
        self.cancel.set()
        p = self._proc
        if p and p.poll() is None:   # (build.py starts codegen and cmake: end the whole tree)
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)

    def run(self, args, cwd, env, on_line=None):
        self.check()   # (a cancel that came before the process starts: it never starts)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.log("> " + " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(args)))
        p = subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, creationflags=flags, text=True, encoding="utf-8", errors="replace")
        self._proc = p
        if self.cancel.is_set():   # (cancelled while it started: stop() may have missed it)
            self.stop()
        tail = []
        try:
            for line in p.stdout:
                line = line.rstrip("\r\n")
                tail.append(line)
                del tail[:-40]
                if on_line:
                    on_line(line)
                if self.cancel.is_set():
                    self.stop()
            p.wait()
        finally:
            self._proc = None
        self.check()
        return p.returncode, tail


def _held(path):
    """Whether another program holds the file so that it can't be moved, replaced or deleted now (Windows: it is open
    without delete sharing). Asked without changing anything: the file is opened for DELETE access and closed again."""
    if not os.path.lexists(path):
        return False
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                    wintypes.DWORD, wintypes.HANDLE)
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    except (ImportError, OSError, AttributeError):   # (not Windows: nothing to ask)
        return False
    h = k32.CreateFileW(os.path.abspath(path), 0x00010000, 7, None, 3, 0x02000000, None)   # (DELETE, share all, existing)
    if h is None or h == wintypes.HANDLE(-1).value:
        return ctypes.get_last_error() in (32, 33)   # (ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION)
    k32.CloseHandle(h)
    return False


def _finish_download(part, target, info, tag, run):
    digest = _sha256(part, run.cancel)
    if digest != info["sha256"]:
        os.remove(part)
        raise KitError("%s does not match the release's SHA-256 (got %s), so it was deleted: Resume downloads it again"
                       % (os.path.basename(target), digest))
    try:
        os.replace(part, target)
    except PermissionError:   # (Windows: the old file there, or the download, is open in another program)
        # (the one that is held: the download itself (.part) or the old file there; when neither can be told, the old
        # file when there is one)
        held = [p for p in (part, target) if _held(p)] or [target if os.path.lexists(target) else part]
        raise NotPlaced("the finished download of %s (SHA-256 checked) could not take its place: %s %s held by another "
                        "program (close the program that holds it, then press Resume; the download is kept and is not "
                        "fetched again)" % (os.path.basename(target), " and ".join(held),
                                            "are" if len(held) > 1 else "is"))
    except OSError as ex:
        raise NotPlaced("the finished download of %s (SHA-256 checked) could not be moved to %s (%s): press Resume to try "
                        "again (the download is kept and is not fetched again)" % (os.path.basename(target), target,
                                                                                    ex.strerror or ex))
    _HASHES[_hash_key(target)] = digest
    with open(target + ".ok", "w", encoding="utf-8") as f:
        f.write(tag)
    run.log("  %s: %d bytes, SHA-256 %s (the release's)" % (os.path.basename(target), info["size"], digest))
    return target


def download(name, info, run, dest=None, tag=""):
    """Download one release asset to dest (resuming its release's .part), check its size and SHA-256, mark it with its
    tag. A .part that is complete already is checked straight away (no request)."""
    dest = dest or DOWNLOADS
    os.makedirs(dest, exist_ok=True)
    target = os.path.join(dest, os.path.basename(kept_path(name, tag)) if tag else name)
    part = part_path(name, tag, dest)
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    if have > info["size"]:
        os.remove(part)
        have = 0
    if have == info["size"]:   # (cancelled while it was checked, or closed before the rename)
        run.log("%s was downloaded already: checking it" % name)
        try:
            return _finish_download(part, target, info, tag, run)
        except (Cancelled, NotPlaced):   # (a held file: downloading it again would not help)
            raise
        except KitError as ex:
            run.log("  %s" % ex)
            have = 0
    run.log("Downloading %s (%.0f MB) from %s" % (name, info["size"] / 1048576, info["url"]))
    for attempt in range(2):
        headers = {"User-Agent": "HoD-Tools"}
        if have:
            headers["Range"] = "bytes=%d-" % have
        req = urllib.request.Request(info["url"], headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if have and r.status != 206:   # (no resume offered: start over)
                    have = 0
                mode = "ab" if have else "wb"
                done, t, over = have, 0, False
                with open(part, mode) as f:
                    while True:
                        if run.cancel.is_set():
                            raise Cancelled("cancelled")
                        b = r.read(1 << 20)
                        if not b:
                            break
                        if done + len(b) > info["size"]:   # (more than the release's file: stop now, read no more)
                            over = True
                            break
                        f.write(b)
                        done += len(b)
                        if time.time() - t > 0.5:
                            t = time.time()
                            run.progress = "Downloading %s: %d of %d MB" % (name, done >> 20, info["size"] >> 20)
            if over:   # (the part is closed: it goes, and nothing more is fetched in this run)
                try:
                    os.remove(part)
                except OSError:
                    pass
                raise KitError("the download of %s was stopped: the server sent more than the release's %d bytes, so it "
                               "is not that release's file; the partial download was deleted and nothing more was "
                               "fetched (Resume downloads it again from the start)" % (name, info["size"]))
            break
        except urllib.error.HTTPError as ex:
            if ex.code == 416 and have and attempt == 0:   # (the server has no more bytes for that range: start over)
                os.remove(part)
                have = 0
                continue
            raise KitError("the download of %s failed (%s); Resume tries again" % (name, ex))
        except (OSError, ValueError, http.client.HTTPException) as ex:   # (IncompleteRead: the connection broke)
            raise KitError("the download of %s failed (%s: %s); Resume tries again" % (name, type(ex).__name__, ex))
    got = os.path.getsize(part)
    if got != info["size"]:
        if got > info["size"]:
            os.remove(part)
        raise KitError("%s: %d bytes arrived, the release has %d; Resume tries again" % (name, got, info["size"]))
    return _finish_download(part, target, info, tag, run)


def _safe_extract(zip_path, out, run, only=None, need=(), word="Resume"):
    """Unpack a zip into out (refusing names that would land outside it), resumable by its .unpacked marker. `only`:
    a test of the names to unpack (None: all); `need`: files (relative to out) that must be there for the marker to
    count (a pruned or damaged folder is unpacked again). A file another program holds in the old folder stops it with
    a KitError naming the file (`word`: the button that tries again)."""
    marker = os.path.join(out, ".unpacked")
    stamp = "%d:%d" % (os.path.getsize(zip_path), int(os.path.getmtime(zip_path)))
    try:
        with open(marker) as f:
            if f.read() == stamp and all(os.path.isfile(os.path.join(out, *n.split("/"))) for n in need):
                return
    except OSError:
        pass
    _rmtree(out)
    if os.path.lexists(out):   # (a file another program holds stayed: unpacking over it would mix two copies)
        held = [os.path.join(a, f) for a, _, fs in os.walk(out) for f in fs] or [out]
        raise KitError("%s could not be replaced: %s is held by another program (close the program that holds it, then "
                       "press %s)" % (out, " and ".join(held[:2]) + (" and %d more" % (len(held) - 2) if len(held) > 2 else ""),
                                      word))
    try:
        os.makedirs(out)
    except OSError as ex:
        raise KitError("%s could not be made (%s): press %s to try again" % (out, ex, word))
    run.log("Unpacking %s" % os.path.basename(zip_path))
    base = os.path.realpath(out)
    try:
        with zipfile.ZipFile(zip_path) as z:
            for i in z.infolist():
                run.check()
                name = i.filename
                bad = ":" in name or name.startswith(("/", "\\")) or ".." in re.split(r"[\\/]", name)
                if not bad:
                    try:
                        dst = os.path.realpath(os.path.join(out, name))
                        bad = os.path.commonpath([base, dst]) != base
                    except (ValueError, OSError):
                        bad = True
                if bad:
                    raise KitError("%s holds a file outside its folder (%s): not used" % (os.path.basename(zip_path), name))
                if only is None or only(name):
                    z.extract(i, out)
    except zipfile.BadZipFile as ex:
        raise KitError("%s is damaged (%s): remove it and download it again" % (os.path.basename(zip_path), ex))
    with open(marker, "w") as f:
        f.write(stamp)


def _env(d, msvc):
    """The environment the setup gives build.py: the toolchain and the package's python first on PATH; INCLUDE and LIB
    from env.json (read from where it is now) when Microsoft's components came without Visual Studio."""
    env = dict(os.environ)
    tc = os.path.join(d, "toolchain")
    path = [os.path.join(tc, "llvm", "bin"), os.path.join(tc, "cmake", "bin"), os.path.join(tc, "ninja"),
            os.path.join(d, "package", "python")]
    env["PATH"] = ";".join(path + [env.get("PATH", "")])
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONUTF8"] = "1"
    for k in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
        env.pop(k, None)
    if msvc and msvc.endswith(".json"):
        j = read_msvc_json(msvc)
        if not j:   # (moved or deleted while the kit is made: the next run looks for them again)
            raise KitError("Microsoft's components in %s can't be used any more: %s" % (msvc, RESUME_HINT))
        env["INCLUDE"], env["LIB"] = j["INCLUDE"], j["LIB"]
    return env


def _jobs():
    return max(1, min(os.cpu_count() or 2, 8))


def _build_tree(d):
    return os.path.join(d, "package", "src", "out", "build", PRESET)


# What a module build replays: kept from the build tree (all else goes; paths under the kit folder).
KEEP_TOP = ("package/sdk/include", "package/sdk/bin", "package/sdk/licenses", "package/src/src",
            "toolchain/llvm/lib/clang")
KEEP_SRC_FILES = re.compile(r"^[^/]+\.(?:toml|txt|json|md)$|^LICENSE$|^CMakeLists\.txt$", re.I)


def _keep_list(d, ref):
    """Relative paths (files or folders) the kit keeps."""
    keep = set(KEEP_TOP)
    src = os.path.join(d, "package", "src")
    for f in os.listdir(src):
        if os.path.isfile(os.path.join(src, f)) and KEEP_SRC_FILES.match(f):
            keep.add("package/src/" + f)
    tree = "package/src/out/build/" + PRESET
    keep |= {tree + "/build.ninja", tree + "/CMakeFiles/rules.ninja", tree + "/CMakeCache.txt"}
    for lib in ref["libs"]:
        keep.add(lib)
    keep.add(ref["compiler"])
    keep.add("toolchain/llvm/bin/lld-link.exe")
    for lic in ("toolchain/llvm/LICENSE.TXT", "toolchain/LICENSE.TXT", "toolchain/llvm/LICENSE.txt"):
        if os.path.isfile(os.path.join(d, lic)):
            keep.add(lic)
    return keep


def _lib_paths(link_libraries):
    """The .lib files a LINK_LIBRARIES value names, quoted ("C:/a b/x.lib") or not (C:/ab/x.lib)."""
    out = []
    for q, bare in re.findall(r'"([^"]+)"|(\S+)', link_libraries):
        if bare.startswith("-"):   # (-lkernel32.lib: a system library found on LIB, not a file of the kit)
            continue
        p = q or bare
        if p.lower().endswith(".lib"):
            out.append(p)
    return out


def _reference(d):
    """What the replay takes from the build tree: the reference module, its libraries and the compiler (relative)."""
    from . import enemymodule
    tree = _build_tree(d)
    ref = enemymodule.reference_commands_in(tree, CONFIG)
    kd = os.path.realpath(d)

    def inside(path):   # (the path relative to the kit, as the files are named; None when outside it)
        try:
            r = os.path.relpath(os.path.realpath(_long(path)), kd)
        except ValueError:   # (another drive)
            return None
        return None if r.startswith("..") or os.path.isabs(r) else r.replace("\\", "/")
    libs = []
    for q in _lib_paths(enemymodule._ninja_unescape(ref["link"].get("LINK_LIBRARIES", ""))):
        r = inside(q)
        if r:
            libs.append(r)
    with open(os.path.join(tree, "CMakeCache.txt"), encoding="utf-8", errors="replace") as f:
        cache = f.read()
    m = re.search(r"^CMAKE_CXX_COMPILER:\w+=(.+)$", cache, re.M)
    comp = inside(m.group(1).strip()) if m else None
    if not comp or not os.path.isfile(os.path.join(kd, comp)):
        raise KitError("the build was configured with a compiler outside the kit (%s)" % (m and m.group(1)))
    return {"module": ref["module"], "libs": libs, "compiler": comp}


def _long(p):
    from . import gamepaths
    return gamepaths.long_path(p)


def _short(p):
    from . import enemymodule
    return enemymodule._short_path(p)


def _prune(d, ref, run):
    keep = {k.lower() for k in _keep_list(d, ref)}   # (Windows names: any case)
    kept, removed = [], []

    def walk(rel):
        full = os.path.join(d, rel) if rel else d
        for name in sorted(os.listdir(full)):
            run.check()
            r = (rel + "/" + name) if rel else name
            p = os.path.join(d, r)
            if r.lower() in keep:
                kept.append({"path": r, "bytes": _size(p)})
            elif os.path.isdir(p) and any(k.startswith(r.lower() + "/") for k in keep):
                walk(r)
            elif name in ("kit.json", "setup.log", MSVC_MARK):
                continue
            else:
                removed.append({"path": r, "bytes": _size(p)})
                _rmtree(p)
    walk("")
    run.log("Kept %d items (%.0f MB), removed %d (%.0f MB)" % (len(kept), sum(k["bytes"] for k in kept) / 1048576,
                                                              len(removed), sum(k["bytes"] for k in removed) / 1048576))
    return kept, removed


# ------------------------------------------------------------------------------------------------ the setup
def _get_asset(name, tag, game, allow, run):
    """A release asset on this PC (a copy that matches the release, else downloaded after the player's yes)."""
    run.check()
    have, skipped = find_asset(name, tag, game, run.cancel)
    for p in skipped:
        run.log("Not using %s: its size or SHA-256 is not the release's" % p)
    if have:
        run.log("Using %s (%.0f MB, already on this PC, SHA-256 checked)" % (have, os.path.getsize(have) / 1048576))
        return have, have
    info = pinned(name, tag)
    if not info:
        raise KitError("this version of the tools knows %s only: update the tools" % _known_text())
    part = complete_part(name, tag, run.cancel)
    changed = False
    if part:   # (all of it is here and it is the release's: nothing to fetch, so no question; never the network here)
        run.log("Using %s (downloaded completely before, SHA-256 checked)" % part)
        try:
            os.makedirs(DOWNLOADS, exist_ok=True)
            return _finish_download(part, kept_path(name, tag), info, tag, run), info["url"]
        except (Cancelled, NotPlaced):   # (NotPlaced: the file is held; said as it is, never a new question)
            raise
        except (KitError, OSError) as ex:   # (it changed or went since it was checked: the question is asked again)
            run.log("  %s" % ex)
            changed = True
    if name not in allow or changed:
        damaged = any(same_release(p, name, tag) for p in skipped)
        raise NeedsConsent({"step": name, "bytes": info["size"], "source": info["url"],
                            "question": "Download %s (%.0f MB) from Wrexxial's official %s release on GitHub (%s)?%s%s"
                                        % (name, info["size"] / 1048576, tag, info["url"],
                                           " (The copy on this PC is damaged.)" if damaged else "",
                                           " (The finished download on this PC changed after it was checked, so it is "
                                           "not used.)" if changed else "")})
    return download(name, info, run, tag=tag), info["url"]


def _live_license(python, tool, cwd, env, run):
    """The license link the release's portable_msvc.py takes from Microsoft's live Visual Studio channel (its
    --license: it contacts Microsoft, so it runs only after the player's yes). Raises KitError when it can't be read."""
    run.progress = "Reading Microsoft's license link"
    code, tail = run.run([python, tool, "--license"], cwd, env)
    links = [x.strip() for x in tail if re.match(r"^https?://\S+\Z", x.strip())]
    if code or not links:
        raise KitError("Microsoft's license link could not be read from its Visual Studio servers (%s): nothing was "
                       "downloaded; Resume tries again" % (" ".join(t for t in tail[-3:] if t.strip()) or "exit %d" % code))
    return links[-1]


def _portable_msvc(python, tool, cwd, env, run, game, allow=()):
    """Microsoft's components into MSVC_DIR with the release's portable_msvc.py (the player accepted the license). The
    script downloads under the license Microsoft's live channel names, so that link is read first (--license) and
    compared with the yes: another link than the one accepted is asked again (NeedsConsent) before --accept-license."""
    live = _live_license(python, tool, cwd, env, run)
    if license_step(live) not in allow:
        run.log("Microsoft's license link is now %s, not the one accepted: asking again before the download" % live)
        later = any(a.startswith(LICENSE_STEP + "@") for a in allow)   # (a yes to a link only known by its hash)
        raise NeedsConsent(_license_ask(live, accepted="" if later or LICENSE_STEP not in allow else LICENSE_URL))
    run.log("Microsoft's license link: %s (the one accepted)" % live)
    run.progress = "Downloading Microsoft's C++ components"

    def msline(line):
        m = re.match(r"^##download (\S+) (\d+) (\d+)$", line)
        if m:
            run.progress = "Downloading Microsoft's C++ components (%s: %d of %d MB)" % (
                m.group(1), int(m.group(2)) >> 20, int(m.group(3)) >> 20)
        else:
            run.log(line)
    code, tail = run.run([python, tool, "--accept-license", MSVC_DIR], cwd, env, msline)
    mj = msvc_json(game)
    if code or not mj:
        raise KitError("downloading Microsoft's C++ components failed: %s" % " ".join(tail[-3:]))
    return mj


def _repair(kit, game, allow, run):
    """Microsoft's components again for a finished kit (the rest of it stays): the license first, then the release
    package (its python and scripts/portable_msvc.py, unpacked into a folder removed afterwards)."""
    tag, d = kit["tag"], kit["dir"]
    run.log("Repairing the clone kit for Wrexxial's %s: Microsoft's C++ components are gone" % tag)
    _need_space(MSVC_DIR, *setup_need(tag, game, False, repair_msvc=True))   # (before anything is asked or fetched)
    if LICENSE_STEP not in allow:
        raise NeedsConsent(_license_ask())
    zp, _src = _get_asset(PACKAGE, tag, game, allow, run)
    tool_dir = os.path.join(d, "msvc-tool")
    try:
        run.progress = "Unpacking Microsoft's download script"
        _safe_extract(zp, tool_dir, run, only=lambda n: n.startswith("python/") or n == "src/scripts/portable_msvc.py",
                      word="Repair")
        python = os.path.join(tool_dir, "python", "python.exe")
        tool = os.path.join(tool_dir, "src", "scripts", "portable_msvc.py")
        if not (os.path.isfile(python) and os.path.isfile(tool)):
            raise KitError("the release package is incomplete (no python or scripts/portable_msvc.py)")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
        for k in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
            env.pop(k, None)
        env["PATH"] = os.path.join(tool_dir, "python") + ";" + env.get("PATH", "")
        mj = _portable_msvc(python, tool, os.path.dirname(tool), env, run, game, allow)
    finally:
        _rmtree(tool_dir)
    try:   # (kit.json says where its components came from now)
        with open(os.path.join(d, "kit.json"), encoding="utf-8") as f:
            k = json.load(f)
        k.update(msvc="portable", msvc_env=mj, repaired=time.strftime("%Y-%m-%d %H:%M:%S"))
        with open(os.path.join(d, "kit.json.part"), "w", encoding="utf-8") as f:
            json.dump(k, f, indent=1)
        os.replace(os.path.join(d, "kit.json.part"), os.path.join(d, "kit.json"))
    except (OSError, ValueError):
        pass
    out = load_kit(tag)
    h = health(out, game) if out else None
    if not h or not h["ok"]:
        raise KitError("the kit still can't build modules after the repair: %s" % (h["why"] if h else "kit.json is damaged"))
    run.progress = "Done"
    run.log("Clone kit repaired: Microsoft's C++ components in %s" % mj)
    return out


def setup(exe=None, allow=(), run=None):
    """Set up (or resume setting up, or repair) the kit for the game in use. `allow`: the "ask" steps the player said
    yes to (asset names, LICENSE_STEP). Raises NeedsConsent at the first step that needs a yes it lacks, Cancelled, or
    KitError. Returns kit.json. While it runs, its tag counts as a user of Microsoft's components (msvc_users)."""
    game = game_info(exe)
    if game["why"]:
        raise KitError(game["why"])
    tag = game["tag"]
    active = tag not in _ACTIVE
    _ACTIVE.add(tag)
    try:
        return _setup(game, set(allow or ()), run or Run(print))
    finally:
        if active:
            _ACTIVE.discard(tag)


def _setup(game, allow, run):
    tag = game["tag"]
    d = kit_dir(tag)
    migrate_downloads(run.cancel)   # (zips older tools kept under the assets' own names: renamed per release now)
    done = load_kit(tag)
    if done:
        h = health(done, game)
        if h["ok"]:
            return done
        if not h["repair"] and not h["match"]["ok"]:   # (the game's runtime: not the kit's to repair, health says so)
            raise KitError(h["why"])
        if not h["rebuild"]:
            return _repair(done, game, allow, run)
        run.log("Repairing the clone kit for Wrexxial's %s: %d of its files are gone or damaged (%s); its steps run again "
                "from the release's files" % (tag, len(h["missing"]), ", ".join(h["missing"][:3])))
    t0 = time.time()
    sizes = {"start": _size(d) if os.path.isdir(d) else 0}
    run.log("Clone kit for Wrexxial's %s in %s" % (tag, d))
    # (the free space it needs, with Microsoft's components when they are to be downloaded: once, before any question)
    _need_space(d, *setup_need(tag, game, msvc_state(game)["ok"]))

    # 1. the release assets
    zips, sources = {}, {}
    for name in ASSETS:
        zips[name], sources[name] = _get_asset(name, tag, game, allow, run)
    assets = []
    for name in ASSETS:
        run.check()
        assets.append({"name": name, "bytes": os.path.getsize(zips[name]), "sha256": _sha256(zips[name], run.cancel),
                       "source": sources[name]})
    if _zip_release(zips[PACKAGE]) != tag:
        raise KitError("%s does not belong to %s" % (PACKAGE, tag))

    # 2. Microsoft's C++ components: which ones (the license is asked before anything is unpacked or fetched)
    ms = msvc_state(game)
    if not ms["ok"] and LICENSE_STEP not in allow:
        raise NeedsConsent(_license_ask())

    # 3. unpack (the zips are data: unpacked into their own folders, nothing in them runs here)
    os.makedirs(d, exist_ok=True)
    if ms["kind"] != "visual-studio":   # (from now on this kit uses Microsoft's components: msvc_users keeps them)
        with open(os.path.join(d, MSVC_MARK), "w") as f:
            f.write(ms["source"] or MSVC_DIR)
    if os.path.lexists(os.path.join(d, "kit.json")):   # (a kit that lost files: no longer taken for a finished one)
        os.remove(os.path.join(d, "kit.json"))
    run.progress = "Unpacking the build tools"
    _safe_extract(zips[PACKAGE], os.path.join(d, "package"), run,
                  need=("python/python.exe", "src/scripts/build.py", "src/scripts/portable_msvc.py", "sdk/bin/rexglue.exe"))
    _safe_extract(zips[TOOLCHAIN], os.path.join(d, "toolchain"), run,
                  need=("cmake/bin/cmake.exe", "ninja/ninja.exe", "llvm/bin/clang++.exe", "llvm/bin/lld-link.exe"))
    pkg = os.path.join(d, "package")
    src, sdk, python = os.path.join(pkg, "src"), os.path.join(pkg, "sdk"), os.path.join(pkg, "python", "python.exe")
    for p in (python, os.path.join(src, "scripts", "build.py"), os.path.join(src, "scripts", "portable_msvc.py"),
              os.path.join(sdk, "bin", "rexglue.exe"), os.path.join(sdk, "bin", "rexruntime.dll")):
        if not os.path.isfile(p):
            raise KitError("the release package is incomplete (%s is missing)" % os.path.relpath(p, d))

    # 4. Microsoft's C++ components: get them when there are none
    vs = ms["source"] if ms["kind"] == "visual-studio" else None
    if ms["ok"]:
        run.log("Microsoft C++ components: %s (%s)" % (ms["detail"], ms["source"]))
        msvc = ms["source"]
    else:
        msvc = _portable_msvc(python, os.path.join(src, "scripts", "portable_msvc.py"), src, _env(d, None), run, game,
                              allow)

    # 5. build.py: codegen of the game (no DLC: an empty DLC folder; the game data the install has), then configure
    assets_dir = os.path.join(src, "assets")
    if not os.path.isfile(os.path.join(assets_dir, "default.xex")):
        gd = game["game_data"]
        os.makedirs(os.path.join(assets_dir, "data", "player_dll"), exist_ok=True)
        pdl = os.path.join(gd, "data", "player_dll")
        for f in os.listdir(pdl) if os.path.isdir(pdl) else []:
            if f.lower().endswith(".dll"):   # (not the title update's .dllp patches: this codegen is the plain game's)
                shutil.copyfile(os.path.join(pdl, f), os.path.join(assets_dir, "data", "player_dll", f))
        shutil.copyfile(os.path.join(gd, "default.xex"), os.path.join(assets_dir, "default.xex.part"))
        os.replace(os.path.join(assets_dir, "default.xex.part"), os.path.join(assets_dir, "default.xex"))
    empty_dlc = os.path.join(d, "no-dlc")
    os.makedirs(empty_dlc, exist_ok=True)
    env = _env(d, msvc)
    stage = {"name": ""}

    def bline(line):
        if line.startswith("##stage "):
            stage["name"] = line[8:].strip()
            run.progress = {"extract": "Extracting the game files", "codegen": "Translating the game code (codegen)",
                            "compile": "Configuring the build"}.get(stage["name"], stage["name"])
            return
        m = re.search(r"phase\s+(\S+): (\w+)", line)
        if m and stage["name"] == "codegen":
            run.progress = "Translating the game code: %s (%s)" % (m.group(1), m.group(2))
        if line.startswith(("[", "error", "warning", "+ ")) or "error" in line.lower():
            run.log(line[:400])
    tree = _build_tree(d)

    def unpack_again():   # (a failed build.py or configure: the next Resume unpacks both zips again, not the same folders)
        for x in ("package", "toolchain"):
            try:
                os.remove(os.path.join(d, x, ".unpacked"))
            except FileNotFoundError:
                pass
            except OSError as ex:
                run.log("  %s could not be deleted (%s): the next Resume may reuse the unpacked folder" % (
                    os.path.join(d, x, ".unpacked"), ex.strerror or ex))
    if not all(os.path.isfile(os.path.join(tree, *f.split("/"))) for f in ("build.ninja", "CMakeFiles/rules.ninja", ".hod-configured")):
        code, tail = run.run([python, os.path.join(src, "scripts", "build.py"), "--sdk-dir", sdk, "--dlc-dir", empty_dlc,
                              "--codegen-only", "--jobs", str(_jobs())], src, env, bline)
        if code:
            unpack_again()
            raise KitError("scripts/build.py failed (exit %d): %s (Resume unpacks the release's zips again first)"
                           % (code, " / ".join(t for t in tail[-4:] if t.strip())))
        sizes["after_codegen"] = _size(d)
        run.progress = "Configuring the build (cmake)"
        cmake = os.path.join(d, "toolchain", "cmake", "bin", "cmake.exe")
        code, tail = run.run([cmake, "--preset", PRESET, "-DCMAKE_PREFIX_PATH=%s" % sdk, "-DCMAKE_BUILD_TYPE=%s" % CONFIG,
                              "-DHARMONYRECOMP_VERSION=%s" % tag], src, env, lambda l: run.log(l[:400]) if "rror" in l else None)
        if code or not os.path.isfile(os.path.join(tree, "build.ninja")):
            unpack_again()
            raise KitError("configuring the build failed (exit %d): %s (Resume unpacks the release's zips again first)"
                           % (code, " / ".join(t for t in tail[-4:] if t.strip())))
        with open(os.path.join(tree, ".hod-configured"), "w") as f:
            f.write(tag)
    sizes["peak"] = _size(d)

    # 6. prune to what the replay needs
    run.check()
    run.progress = "Keeping what a module build needs"
    ref = _reference(d)
    stamp = runtime_stamp(os.path.join(sdk, "bin", "rexruntime.dll"))
    kept, removed = _prune(d, ref, run)
    kit = {
        "version": KIT_VERSION, "tag": tag, "repo": REPO, "made": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seconds": int(time.time() - t0), "assets": assets,
        "msvc": "visual-studio" if vs and msvc == vs else "portable",
        "msvc_env": msvc if msvc and msvc.endswith(".json") else "",
        "reference": ref["module"], "compiler": ref["compiler"], "libs": ref["libs"],
        "codegen": "package/sdk/bin/rexglue.exe", "runtime_dll": "package/sdk/bin/rexruntime.dll",
        "runtime_stamp": list(stamp), "runtime_bytes": os.path.getsize(os.path.join(sdk, "bin", "rexruntime.dll")),
        "sdk": "package/sdk", "src": "package/src",
        "build_dir": "package/src/out/build/" + PRESET, "build_ninja": "package/src/out/build/%s/build.ninja" % PRESET,
        "entry_config": "package/src/harmonyrecomp_config_tu2.toml", "toolchain": "toolchain/llvm/bin",
        # (where the kit was made: build.ninja names its files by these paths; a kit moved since is read with them
        # swapped for its folder now)
        "made_in": [os.path.realpath(d), _short(os.path.realpath(d))],
        "sizes": dict(sizes, after_prune=_size(d)),
        "kept": kept, "removed": removed,
    }
    with open(os.path.join(d, "kit.json.part"), "w", encoding="utf-8") as f:
        json.dump(kit, f, indent=1)
    os.replace(os.path.join(d, "kit.json.part"), os.path.join(d, "kit.json"))
    run.progress = "Done"
    run.log("Clone kit ready: %.0f MB (%.0f MB at most while it was made), %d s" % (
        kit["sizes"]["after_prune"] / 1048576, sizes["peak"] / 1048576, kit["seconds"]))
    out = load_kit(tag)
    lost = kit_missing(out) if out else ["kit.json"]
    if lost:
        raise KitError("the kit is incomplete after pruning (%s)" % ", ".join(lost[:3]))
    return out


class _Remover:
    """Deletes files and folders as far as it can, measuring the bytes freed and noting what stayed (once each)."""
    def __init__(self):
        self.freed = 0
        self.left = []

    def rm(self, path):
        if not os.path.lexists(path):
            return
        before = _size(path)
        _rmtree(path)
        self.freed += before - (_size(path) if os.path.lexists(path) else 0)
        if os.path.isdir(path):   # (name the files that stayed, not just their folder)
            stayed = [os.path.join(a, f) for a, _, fs in os.walk(path) for f in fs]
            self.left.extend(stayed or [path])
        elif os.path.lexists(path):
            self.left.append(path)

    def done(self):
        try:
            if os.path.isdir(KITS) and not os.listdir(KITS):
                os.rmdir(KITS)
        except OSError:
            pass
        left = list(dict.fromkeys(self.left))   # (kit.json, held, is named once: by itself and in its folder's walk)
        if left:
            raise KitError("%.0f MB freed, but %d item(s) could not be deleted (another program may be using them: close it "
                           "and press Remove again): %s" % (self.freed / 1048576, len(left), "; ".join(left[:3])))
        return self.freed


def remove(tag, with_downloads=True):
    """Remove the kit for `tag` (any release, also one the game in use is not), our downloads of that release (finished
    or partial; an unmarked zip only when its SHA-256 is that release's), and Microsoft's components we downloaded when
    no other kit uses them (msvc_users). The setup's own files (<install>\\.setup) are never touched. Returns the bytes
    freed (measured: what was there before less what is left). When a file can't be deleted (another program holds
    it), everything else still goes, kit.json and the markers first (so what is left is never taken for a finished
    kit, and does not keep Microsoft's components), and KitError names what is left (each item once)."""
    if tag in _ACTIVE:
        raise KitError("clone building for Wrexxial's %s is being set up: cancel it first" % tag)
    migrate_downloads()   # (old-named zips get their release's name first: another release's is kept under it)
    d = kit_dir(tag)
    r = _Remover()
    for x in ("kit.json", MSVC_MARK, "package/.unpacked", "toolchain/.unpacked"):   # (first: never a kit, never a user)
        r.rm(os.path.join(d, *x.split("/")))
    r.rm(d)
    if with_downloads:
        for name in ASSETS:
            r.rm(kept_path(name, tag))   # (ours, named for this release)
            r.rm(kept_path(name, tag) + ".ok")
            p = os.path.join(DOWNLOADS, name)   # (one older tools kept under the asset's own name)
            # (an unmarked one by its SHA-256: another release's zip, or an unknown file, is never removed here)
            if os.path.isfile(p) and download_release(p, name) == tag:
                r.rm(p)
                r.rm(p + ".ok")
            elif not os.path.isfile(p) and os.path.isfile(p + ".ok"):
                r.rm(p + ".ok")
            r.rm(part_path(name, tag))
        try:
            if os.path.isdir(DOWNLOADS) and not os.listdir(DOWNLOADS):
                os.rmdir(DOWNLOADS)
        except OSError:
            pass
    if not msvc_users(exclude=tag) and os.path.isdir(MSVC_DIR):
        r.rm(MSVC_DIR)
    return r.done()


def remove_unknown():
    """Remove the files in our downloads that belong to no release (unknown_downloads). Returns the bytes freed."""
    migrate_downloads()   # (old-named zips of a known release are renamed for it, never taken for unknown ones)
    r = _Remover()
    for p in unknown_downloads():
        r.rm(p)
        r.rm(p + ".ok")
    try:
        if os.path.isdir(DOWNLOADS) and not os.listdir(DOWNLOADS):
            os.rmdir(DOWNLOADS)
    except OSError:
        pass
    return r.done()


def remove_msvc():
    """Remove Microsoft's components we downloaded (work\\clonekit\\msvc) when no kit uses them (msvc_users: also an
    unfinished one past Microsoft's step, or a setup running now; e.g. left after a kit was removed while one of its
    files was held). Returns the bytes freed."""
    users = msvc_users()
    if users:
        t = users[0]
        if t in _ACTIVE:
            raise KitError("clone building for Wrexxial's %s is being set up and uses Microsoft's C++ components: wait for "
                           "it or cancel it first" % t)
        how = "still uses" if os.path.isfile(os.path.join(kit_dir(t), "kit.json")) else "is set up partly, and its Resume uses"
        raise KitError("the clone kit for Wrexxial's %s %s Microsoft's C++ components: remove it first" % (t, how))
    r = _Remover()
    r.rm(MSVC_DIR)
    return r.done()
