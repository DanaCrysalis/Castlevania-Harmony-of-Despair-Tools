"""The `xex-clone` converter for the CVHDmods Nathan port (docs/research/NATHAN_PORT.md, item D11): Nathan's code
module `dllTest12.dll`, made from the player's own Simon module.

Input: `dllSimon.dll` from the official DLC package 15 (Simon 8-bit), `dlc:15/data/player/dllSimon.dll`.
Steps, each checked against Dana's pinned values (`mods/nathan/data/nathan_module_patches.json` in his CVHDmods):
  1. rebase to 0x836C0000 with our own rebase (enemyclone.clone: `lis` high halves in code, in-image words in data,
     the XEX header fields, the export table base, the original PE name), as a plain XEX2 without enemyclone's
     AI-area padding: the image keeps its own size and the security info keeps the source's own image size field.
     The result must have Dana's rebased sha256.
     enemyclone's rebase is NOT the same as Dana's xexrebase.py; it differs in six ways: (a) an `addis` with rA != 0
     is moved by ours, (b) our `lis` range starts at 0x835A where his starts at 0x8359, (c) ours finds the code by
     the name `.text`, his by the section flag 0x20, (d) the two handle a resource that overlaps the image
     differently, (e) ours moves only the first resource entry, (f) ours does not check the entry point or the
     imports. None of the six occurs on Simon's dllSimon.dll: the pinned rebased and final sha256 (equal to Dana's)
     prove it for this one module. Reusing rebase() for any other module has no such guarantee;
  2. Dana's 12 in-place byte patches (a new `.nathan` code section, sprite path, motion table, vtable entries,
     character id 12), each only where its original bytes have Dana's sha256. The result must have his final sha256.

The new bytes are Dana's own (ids, pointers, his hold-to-spin PPC code); the original bytes are known by hash only,
so no game data is carried here. Unpacking writes two temporary files to a private folder in the system temp
directory (never a game folder): a copy of the encrypted source for hodxex.exe to read, and the decrypted image
hodxex.exe writes back (which is game code). Both are removed afterwards; a failed removal is an error, not
ignored. Nothing else is written to disk.
"""
import hashlib
import os
import struct
import tempfile

from . import enemyclone

SOURCE_NAME = "dllSimon.dll"
SOURCE_PACKAGE = 15
SOURCE_PATH = "data/player/dllSimon.dll"   # inside package 15's folder
SOURCE_SHA256 = "c70aede8df743da3b6b90a6a8c77876eafc22ad6603c7a8ee1c2d295b31a33ab"
SOURCE_BASE = 0x835A0000
OUTPUT_NAME = "dllTest12.dll"
OUTPUT_PATH = "data/player/dllTest12.dll"
NEW_BASE = 0x836C0000
REBASED_SHA256 = "e29700f608757a7f3498a0ffb502de5b3d455533638ce62b5d284ecf7dd6ad3a"
RESULT_SHA256 = "73d4b527997d81302f164b7f792b69e23f414b002f88d9d225dc7abb45e8801c"

# (file offset in the rebased XEX, sha256 of the original bytes there, new bytes, what) - Dana's list, in his order.
PATCHES = (
    (0x10F6, "beead77994cf573341ec17b58bbf7eb34d2711c993c1d976b128b3188dc1829a", "09",
     "section count +1 (.nathan)"),
    (0x1328, "015275e61fa0d0751c1d9f45541c7804c895404455470710ade3786f282f2da0",
     "2e6e617468616e000002000000c002000002000000c002", ".nathan section header"),
    (0x134C, "df3f619804a92fdb4057192dc43dd748ea778adc52bc498ce80524c014b81119", "20000060",
     ".nathan section flags (code, executable)"),
    (0x2CB4, "27dc2c78dff421114738ffae82218a513c786d18849bd11506c4eeb553311c48",
     "6e617468616e2f705f6e617468616e2e6f7064", "in-level sprite path: nathan/p_nathan.opd"),
    (0x2E73, "dbc1b4c900ffe48d575b5da5c638040125f65db0fe3e24494b76ea986457d986", "1e",
     "motion table byte (spin hold)"),
    (0x33CB, "5bdd1b6f9e339792888b7ad2c30fa86c225a45f46fc75918ab235a5a1a0f391f", "1c000000020000001d00000002",
     "motions 191/192 -> slots 28/29, looping"),
    (0x3A41, "074c12bbb278138898d9883b5ad207b130fd6d10c318046826e6bd5ae6ed13e0", "6ec098",
     "vtable entry 86 (setState) -> .nathan hook"),
    (0x3B25, "c8816f8050234b20df262379dc60e6a17f13ddbeffd57556919f76f6828b8fa3", "6e4018836e4018",
     "vtable entries 143/144 (character ID) -> li r3,12"),
    (0x3D6D, "ff77cac004ed21c5531b3db81faa6331f43b08e22f6f05bec9fbcc9347aba7d8", "6ec000",
     "state 23 update -> .nathan hook"),
    (0x3D85, "98571b1e3351770a8325f75b64e12e6ce477e1d29402f0a1e3812f7b7f50a87c", "6ec04c",
     "state hook -> .nathan"),
    (0x25018, "af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc", "3860000c4e800020",
     "li r3,12; blr (character ID 12)"),
    (0x2D000, "52a3e0804d93dc525ec3c67ef8ac5b01756ecf0513e36f3c19435e4c82cb5d29",
     "816300042b0b0000419a0040814b02482f0a00bf409a0034814b0060814a000c814a0000714a0020394000024082001839400001"
     "914b024439400000914b024c39400003914b02644bfe5420816300042b0b0000419a0040814b02482f0a00c0409a0034814b0060"
     "814a000c814a0000714a0020394000024082001839400008914b024439400000914b024c39400003914b02644bfe553c8163023c"
     "2f0b0017419a00102f0b0018419a0050480000a02f040001409a009881630060816b000c816b0000716b002041820084816302482f"
     "0b00bf419a006c2f0b00bb409a00703960000291630264806300b8388000bf38a000004bfefe042f040008409a005081630060816b"
     "000c816b0000716b00204182003c816302482f0b00c0419a00242f0b00bc409a00283960000291630264806300bc388000c038a000"
     "004bfefdbc39600002916302644e8000204bfe8544",
     ".nathan section code (hold-to-spin hooks)"),
)


class XexCloneError(ValueError):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def rebase(xex, image, new_base=NEW_BASE, new_name=OUTPUT_NAME):
    """A plain XEX2 of `image` (the module's flat image, from `xex`) moved to `new_base` with its original PE name
    set to `new_name`: enemyclone.clone without the clone slot padding (the file ends with the image and the security
    info's image size field gets back the source's own value, which Dana never changes). Refuses an image whose size
    is not that value. Returns (bytes, enemyclone's report)."""
    try:
        pe_off = enemyclone._be32(xex, 8)
        sec = enemyclone._be32(xex, 0x10)
        orig_size = enemyclone._be32(xex, sec + 4)
    except (struct.error, IndexError) as e:
        raise XexCloneError("rebase: the module's headers are not as expected (%s)" % e)
    if len(image) != orig_size:
        raise XexCloneError("rebase: the image is 0x%X bytes but the module's security info says 0x%X"
                            % (len(image), orig_size))
    try:
        out, rep = enemyclone.clone(xex, image, new_base, {}, new_pe_name=new_name, max_image=None)
    except enemyclone.CloneError as e:
        raise XexCloneError("rebase: %s" % e)
    except (struct.error, IndexError, KeyError, UnicodeDecodeError) as e:
        raise XexCloneError("rebase: the module's headers are not as expected (%s)" % e)
    out = bytearray(out[:pe_off + len(image)])
    enemyclone._put32(out, sec + 4, orig_size)
    return bytes(out), rep


def apply_patches(data, patches=PATCHES):
    """`data` with each (offset, original sha256, new hex, what) applied, refusing any whose original bytes differ
    that falls outside the file, or that overlaps an earlier patch in the list. Returns (bytes, [report rows])."""
    out = bytearray(data)
    rows = []
    done = []   # (start, end, what) of the patches applied so far
    for off, orig_sha, new_hex, what in patches:
        new = bytes.fromhex(new_hex)
        if off < 0 or off + len(new) > len(out):
            raise XexCloneError("patch at 0x%X (%s) is outside the file (%d bytes)" % (off, what, len(out)))
        for start, end, other in done:
            if off < end and start < off + len(new):
                raise XexCloneError("patch at 0x%X (%s) overlaps the patch at 0x%X (%s)" % (off, what, start, other))
        done.append((off, off + len(new), what))
        got = sha256(bytes(out[off:off + len(new)]))
        if got != orig_sha:
            raise XexCloneError("patch at 0x%X (%s): the original bytes differ (sha256 %s..., expected %s...)"
                                % (off, what, got[:8], orig_sha[:8]))
        out[off:off + len(new)] = new
        rows.append({"offset": off, "size": len(new), "what": what})
    return bytes(out), rows


def unpack_bytes(xex, name=SOURCE_NAME):
    """The flat image of a retail XEX given as bytes. hodxex.exe works on files: the source is copied to a private
    temporary folder (never a game folder) and hodxex.exe writes the decrypted image next to it; both files and the
    folder are removed afterwards. Any failure, including a failed removal, raises XexCloneError. `name`: the module's
    file name in the messages (Simon's by default; hodlib/moduleclone.py passes its templates')."""
    try:
        tmpdir = tempfile.mkdtemp(prefix="xexclone_")
    except OSError as e:
        raise XexCloneError("unpacking %s: could not make a temporary folder (%s)" % (name, e))
    src = os.path.join(tmpdir, "source.xex")
    img = os.path.join(tmpdir, "image.bin")
    image = err = None
    try:
        with open(src, "wb") as f:
            f.write(xex)
        image = enemyclone.unpack(src, img)
    except enemyclone.CloneError as e:
        err = "unpacking %s: %s" % (name, e)
    except OSError as e:   # hodxex.exe could not be started (blocked, missing access) or a temporary file failed
        err = "unpacking %s: could not run tools/bin/hodxex.exe or use its temporary files (%s)" % (name, e)
    left = []
    for p in (src, img):
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError as e:
            left.append("%s (%s)" % (p, e))
    if not left:
        try:
            os.rmdir(tmpdir)
        except OSError as e:
            left.append("%s (%s)" % (tmpdir, e))
    if left:
        msg = "could not remove the temporary files, delete them by hand: %s" % "; ".join(left)
        err = "%s; also %s" % (err, msg) if err else "unpacking %s: %s" % (name, msg)
    if err:
        raise XexCloneError(err)
    return image


def build(source, unpack=unpack_bytes, source_sha=SOURCE_SHA256, rebased_sha=REBASED_SHA256,
          result_sha=RESULT_SHA256, patches=PATCHES, new_base=NEW_BASE, new_name=OUTPUT_NAME):
    """Nathan's module from Simon's `dllSimon.dll` bytes. Returns (dllTest12.dll bytes, report). Raises XexCloneError
    when the source is not the expected file, the rebase does not give Dana's bytes, or any patch's original bytes
    differ. (The keyword arguments exist for the tests; the defaults are the real job.)"""
    if not isinstance(source, (bytes, bytearray)):
        raise XexCloneError("the source must be bytes")
    source = bytes(source)
    got = sha256(source)
    if got != source_sha:
        raise XexCloneError("%s is not the expected Simon module from DLC package %d (sha256 %s..., expected %s...)"
                            % (SOURCE_NAME, SOURCE_PACKAGE, got[:8], source_sha[:8]))
    if source[:4] != b"XEX2":
        raise XexCloneError("%s is not an XEX2 module" % SOURCE_NAME)
    image = unpack(source)
    rebased, rep = rebase(source, image, new_base, new_name)
    got = sha256(rebased)
    if got != rebased_sha:
        raise XexCloneError("the rebased module differs from Dana's (sha256 %s..., expected %s...)"
                            % (got[:8], rebased_sha[:8]))
    out, rows = apply_patches(rebased, patches)
    got = sha256(out)
    if got != result_sha:
        raise XexCloneError("the patched module differs from Dana's (sha256 %s..., expected %s...)"
                            % (got[:8], result_sha[:8]))
    report = {
        "source_sha256": source_sha, "from": rep["from"], "to": rep["to"], "lis": rep["lis"], "words": rep["words"],
        "image_size": len(image), "rebased_sha256": rebased_sha, "patches": rows, "result_sha256": result_sha,
        "size": len(out), "name": new_name,
    }
    return out, report


def official_clone(source, new_base, new_name, unpack=unpack_bytes, name="the player module"):
    """A plain XEX2 of an official (retail: encrypted, compressed) player module's `source` bytes, moved to `new_base`
    with its original PE name set to `new_name` -> (bytes, report). The character-slot path for a seat's module made
    from another template than Simon (CHARACTER_SLOTS_DESIGN §4): unpack (hodxex.exe) and rebase, nothing else. No
    pinned hashes here (unlike build()): the module bytes are the player's own, so the checks are structural. The
    rebase is enemyclone's (`lis` high halves in .text, in-image words in the data sections, the XEX header fields);
    the six ways it differs from Dana's xexrebase.py (module docstring) were checked for Simon only, so a module
    made here needs its own game check (G2). The image may be larger than an enemy clone slot (Alucard's is
    0x90000): the seat slot is checked by playermodule.placement at build time."""
    if not isinstance(source, (bytes, bytearray)):
        raise XexCloneError("the source must be bytes")
    source = bytes(source)
    if source[:4] != b"XEX2":
        raise XexCloneError("%s is not an XEX2 module" % name)
    image = unpack(source, name)
    if image[:2] != b"MZ":
        raise XexCloneError("%s did not unpack to a PE image" % name)
    out, rep = rebase(source, image, new_base, new_name)
    return out, {"from": rep["from"], "to": rep["to"], "lis": rep["lis"], "words": rep["words"],
                 "image_size": len(image), "size": len(out), "name": new_name}
