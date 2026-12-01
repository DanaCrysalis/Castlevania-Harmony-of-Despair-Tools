"""A plain XEX2 DLL written from scratch: PE image + XEX2 header (FROM_SCRATCH_ENEMY_DESIGN.md P0.3).

What both runtimes' loaders (rexglue's xex_module.cpp / user_module.cpp, Xenia's code) and both codegens need:

  XEX2 header   magic, module flags 0x9 (title | DLL), header size, security info offset, optional headers:
                FILE_FORMAT_INFO (0x3FF: no encryption, no compression), ENTRY_POINT (0x10100: DllMain),
                IMAGE_BASE (0x10201), ORIGINAL_PE_NAME (0x183FF). No import libraries.
  security info image size, load address, the XEX export table's address (+0x160), page descriptors (+0x180
                count, then {(pages << 4) | type, SHA-1}: 1 code, 2 data, 3 read-only; 64 KB pages). The digests
                and the RSA signature are left zero: no loader we target checks them (an unsigned XEX never loads on
                a retail console; a modded console's patched kernel skips the checks; packaging for it comes later).
  PE image      MZ (the loader compares the first word with 0x00905A4D), PE, machine 0x01F2 (PowerPC BE),
                32BIT_MACHINE | DLL | EXECUTABLE, a 0xE0-byte optional header (0x10B, subsystem 14 = Xbox),
                sections .rdata / .pdata / .text / .data with raw = virtual addresses, and the exception directory
                pointing at .pdata (codegen fails without it, and finds every function start from it).
  export 1      the XEX export table {magic 48000000 00485645 48000000, module number, version, image base >> 16,
                count, base ordinal 1, ordinal offsets}; GetProcAddress(1) reads it.

Layout (offsets from the image base, 64 KB pages): headers + .rdata + .pdata from 0 (read-only), .text on the next
page(s) (code), .data on the last (data).
"""
import struct

PAGE = 0x10000
RO_AT = 0x1000
EXPORT_MAGIC = (0x48000000, 0x00485645, 0x48000000)


class XexError(ValueError):
    pass


def _align(v, a):
    return (v + a - 1) & ~(a - 1)


def write(module, base, pe_name, export_ordinal1="factory", entry="dllmain"):
    """Link `module` (ppcasm.Module) at `base` and wrap it. -> (xex bytes, info {symbols, pdata, funcs, layout})."""
    if base & 0xFFFF:
        raise XexError("the image base must be a multiple of 0x10000")
    # sizes first (layout does not depend on addresses)
    dry = module.link(base, RO_AT, 0x10000000, 0x20000000)
    ro_size = len(dry["ro"]) + 48           # (+ the XEX export table)
    pdata_at = _align(RO_AT + ro_size, 0x10)
    pdata_size = 8 * len(dry["pdata"])
    text_at = _align(pdata_at + pdata_size, PAGE)
    data_at = _align(text_at + len(dry["text"]), PAGE)
    image_size = _align(data_at + max(len(dry["data"]), 0x100), PAGE)
    L = module.link(base, RO_AT, text_at, data_at)
    sym = L["symbols"]
    if export_ordinal1 not in sym or entry not in sym:
        raise XexError("the module has no %s or %s" % (export_ordinal1, entry))
    exports_at = RO_AT + len(L["ro"])
    exports_at = _align(exports_at, 4)
    rdata = bytearray(L["ro"]).ljust(exports_at - RO_AT, b"\0")
    rdata += struct.pack(">12I", *EXPORT_MAGIC, 0, 0, 0, 0, 0x1000, base >> 16, 1, 1, sym[export_ordinal1] - (base & 0xFFFF0000))
    pdata = b"".join(struct.pack(">II", start, (prolog & 0xFF) | ((words & 0x3FFFFF) << 8) | (1 << 30))
                     for start, prolog, words in sorted(L["pdata"]))
    if pdata_at < RO_AT + len(rdata):
        raise XexError("layout overlap")
    text, data = L["text"], L["data"]
    img = bytearray(image_size)
    img[0:4] = b"MZ\x90\x00"
    struct.pack_into("<I", img, 0x3C, 0x80)
    pe = 0x80
    img[pe:pe + 4] = b"PE\0\0"
    sections = [(b".rdata", RO_AT, len(rdata), 0x40000040), (b".pdata", pdata_at, len(pdata), 0x40000040),
                (b".text", text_at, len(text), 0x60000020), (b".data", data_at, max(len(data), 0x100), 0xC0000040)]
    struct.pack_into("<HHIIIHH", img, pe + 4, 0x01F2, len(sections), 0x60000000, 0, 0, 0xE0, 0x2102)
    oh = pe + 24
    struct.pack_into("<HBBIII", img, oh, 0x10B, 8, 0, len(text), len(rdata) + len(pdata) + len(data), 0)
    struct.pack_into("<IIII", img, oh + 16, sym[entry] - base, text_at, RO_AT, base)
    struct.pack_into("<II", img, oh + 32, PAGE, 0x200)
    struct.pack_into("<HHHHHH", img, oh + 40, 4, 0, 0, 0, 4, 0)
    struct.pack_into("<IIII", img, oh + 56, image_size, 0x1000, 0, 0)
    struct.pack_into("<HH", img, oh + 68, 14, 0)
    struct.pack_into("<IIIIII", img, oh + 72, 0x40000, 0x2000, 0x100000, 0x1000, 0, 16)
    struct.pack_into("<II", img, oh + 96 + 8 * 3, pdata_at, len(pdata))      # IMAGE_DIRECTORY_ENTRY_EXCEPTION
    sh = oh + 0xE0
    for i, (n, va, vs, ch) in enumerate(sections):
        o = sh + 40 * i
        img[o:o + 8] = n.ljust(8, b"\0")
        struct.pack_into("<IIII", img, o + 8, vs, va, _align(vs, 0x200), va)
        struct.pack_into("<I", img, o + 36, ch)
    if sh + 40 * len(sections) > RO_AT:
        raise XexError("PE headers too large")
    img[RO_AT:RO_AT + len(rdata)] = rdata
    img[pdata_at:pdata_at + len(pdata)] = pdata
    img[text_at:text_at + len(text)] = text
    img[data_at:data_at + len(data)] = data
    pages = [(text_at // PAGE, 3), ((data_at - text_at) // PAGE, 1), ((image_size - data_at) // PAGE, 2)]
    name = pe_name.encode("ascii") + b"\0"
    namefield = struct.pack(">I", 4 + _align(len(name), 4)) + name.ljust(_align(len(name), 4), b"\0")
    opts = [(0x3FF, None, struct.pack(">IHH", 8, 0, 0)), (0x10100, sym[entry], None), (0x10201, base, None),
            (0x183FF, None, namefield)]
    hdr = bytearray(0x18 + 8 * len(opts))
    data_off = len(hdr)
    blobs, entries = bytearray(), []
    for key, val, blob in opts:
        if blob is None:
            entries.append((key, val))
        else:
            entries.append((key, data_off + len(blobs)))
            blobs += blob
            while len(blobs) % 8:
                blobs += b"\0"
    sec_off = _align(data_off + len(blobs), 0x10)
    sec = bytearray(0x184 + 24 * len(pages))
    struct.pack_into(">II", sec, 0, len(sec), image_size)
    struct.pack_into(">III", sec, 0x108, 0x174, 0, base)
    struct.pack_into(">I", sec, 0x160, base + exports_at)
    struct.pack_into(">III", sec, 0x178, 0xFFFFFFFF, 0xFFFFFFFF, len(pages))
    for i, (cnt, typ) in enumerate(pages):
        struct.pack_into(">I", sec, 0x184 + 24 * i, (cnt << 4) | typ)
    header_size = _align(sec_off + len(sec), 0x1000)
    struct.pack_into(">4sIIIII", hdr, 0, b"XEX2", 0x9, header_size, 0, sec_off, len(entries))
    for i, (k, v) in enumerate(entries):
        struct.pack_into(">II", hdr, 0x18 + 8 * i, k, v)
    x = bytearray(header_size)
    x[0:len(hdr)] = hdr
    x[data_off:data_off + len(blobs)] = blobs
    x[sec_off:sec_off + len(sec)] = sec
    info = {"symbols": sym, "pdata": sorted(L["pdata"]), "funcs": L["funcs"], "base": base, "image_size": image_size,
            "layout": {"rdata": RO_AT, "exports": exports_at, "pdata": pdata_at, "text": text_at, "data": data_at},
            "text": text, "text_at": base + text_at}
    return bytes(x) + bytes(img), info
