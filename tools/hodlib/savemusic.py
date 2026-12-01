"""The music the game's save remembers for each chapter, put right when a chapter's music changes.

The save (savedata.dat, 15,104 bytes) keeps three music keys per chapter (u32 at 13520 + 12*ch + 4*slot; slot 0 the
stage music, 1 the boss music, 2 the extra one) and a flag byte each (13913 + 3*ch + slot). A key is the game's hash of
a cue name (FNV-1 32 bit, sub_825BFF28; 0 for no cue). The first time the game sees a chapter it writes the stage's
own music there (sub_823F27A8 -> sub_82592760, flag 1), and from then on the stage starts with the saved key
(sub_82593438) for as long as a track of that name is in the game. So after a level's music changes, the chapter
keeps playing the old music whenever the old track still exists somewhere (a shipped track such as BGM_1_1, a music
pack's, another level's): a new package number doesn't help, another chapter number does.

refresh() clears, for the chapters an install put in, every saved key that isn't the music the chapter has now (key 0
and flag 0: the game takes the stage's own music again and saves that). That includes a pick from the game's music
menu, which can't be told from a key left by earlier music (a save stuck before this fix included)."""
import glob
import os
import shutil
import struct
import time
import uuid

from .stage import StageDef

SAVE_SIZE = 15104
KEYS = 13520      # + 12*ch + 4*slot: u32 cue key
FLAGS = 13913     # + 3*ch + slot: u8, set once the key is written
MAX_CHAPTER = 32  # (the save's arrays hold 32 chapters)
TITLE_ID = "58410A7A"


def cue_key(cue):
    """The game's key of a cue name (sub_825992C0 / sub_825BFF28): FNV-1, 0 for an empty name."""
    if not cue:
        return 0
    h = 0x811C9DC5
    for b in cue.encode("ascii", "replace"):
        h = ((h * 0x01000193) & 0xFFFFFFFF) ^ b
    return h


def chapter_music(content_dir):
    """{chapter: (stage cue, boss cue, extra cue)} of the stages installed in a DLC folder (the first of a chapter)."""
    out = {}
    for d in sorted(glob.glob(os.path.join(glob.escape(content_dir), "*", "data", "stage", "stage[0-9][0-9]_def.dat"))):
        folder = os.path.dirname(os.path.dirname(os.path.dirname(d)))
        name = os.path.basename(folder)
        if name.endswith(".old") or name.startswith("hodmod_") or \
                os.path.basename(d) != "stage%s_def.dat" % name[-2:]:   # (a package's own def file only)
            continue
        try:
            with open(d, "rb") as f:
                defs = StageDef.parse_all(f.read())
        except (OSError, ValueError, struct.error):
            continue
        for sd in defs:
            out.setdefault(sd.chapter, (sd.bgm or "", sd.bgm_boss or "", sd.bgm_extra or ""))
    return out


def save_files(content_dir):
    """Every save of the game whose DLC folder is `content_dir` (<root>/<profile>/58410A7A/00000001/<name>/savedata.dat)."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(content_dir))))
    return sorted(p for p in glob.glob(os.path.join(glob.escape(root), "*", TITLE_ID, "00000001", "*", "savedata.dat"))
                  if os.path.isfile(p))


def stale_slots(data, chapter, new):
    """The slots (0-2) of `chapter` whose saved key must go: `new` is the chapter's (stage, boss, extra) cues after the
    install."""
    out = []
    for s in range(3):
        key = struct.unpack_from(">I", data, KEYS + 12 * chapter + 4 * s)[0]
        flag = data[FLAGS + 3 * chapter + s]
        if not key and not flag:
            continue   # (nothing saved: the game takes the stage's own music)
        if key == cue_key(new[s]):
            continue   # (already the chapter's music)
        out.append(s)
    return out


BACKUPS_KEPT = 20   # (the newest save backups stay; each is a whole save file)


def _trim_backups(backup_dir, keep=BACKUPS_KEPT):
    """Keep the `keep` newest savedata_*.dat backups in backup_dir."""
    try:
        files = sorted((os.path.join(backup_dir, f) for f in os.listdir(backup_dir)
                        if f.startswith("savedata_") and f.endswith(".dat")),
                       key=lambda p: (os.path.getmtime(p), p), reverse=True)
    except OSError:
        return
    for p in files[keep:]:
        try:
            os.remove(p)
        except OSError:
            pass


def refresh(content_dir, chapters, backup_dir=None, saves=None):
    """After an install: clear the saved music of `chapters` wherever it isn't the chapter's music now. Returns the
    saves changed. OSError when a save can't be written (the install itself stands: say so)."""
    after = chapter_music(content_dir)
    changed = []
    for path in save_files(content_dir) if saves is None else saves:
        try:
            with open(path, "rb") as f:
                data = bytearray(f.read())
        except OSError:
            continue
        if len(data) != SAVE_SIZE:
            continue
        hit = False
        for ch in dict.fromkeys(chapters):
            if not (isinstance(ch, int) and 1 <= ch <= MAX_CHAPTER) or ch not in after:
                continue
            for s in stale_slots(data, ch, after[ch]):
                struct.pack_into(">I", data, KEYS + 12 * ch + 4 * s, 0)
                data[FLAGS + 3 * ch + s] = 0
                hit = True
        if not hit:
            continue
        if backup_dir:
            os.makedirs(backup_dir, exist_ok=True)
            shutil.copyfile(path, os.path.join(backup_dir, "savedata_%s_%s.dat" % (time.strftime("%Y%m%d-%H%M%S"),
                                                                                    uuid.uuid4().hex[:6])))
            _trim_backups(backup_dir)
        tmp = "%s.%s.tmp" % (path, uuid.uuid4().hex[:6])
        try:
            with open(tmp, "wb") as f:
                f.write(data)
            for k in range(20):   # (a sync client may hold the save for a moment)
                try:
                    os.replace(tmp, path)
                    break
                except PermissionError:
                    if k == 19:
                        raise
                    time.sleep(0.1)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        changed.append(path)
    return changed


def refresh_note(content_dir, chapters, warnings, backup_dir=None):
    """refresh(), a failure added to `warnings` (the install is in either way)."""
    try:
        return refresh(content_dir, chapters, backup_dir)
    except OSError as e:
        warnings.append("installed, but the game's save could not be told about the new music (%s): if the chapter "
                        "still plays its old music, use the mod loader's Clear chapter save data on it" % (e.strerror or e))
        return []
