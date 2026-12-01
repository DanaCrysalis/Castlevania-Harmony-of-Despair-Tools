"""TXRC text resources (data/text/textres[NN]_<lang>.txrc), decoded from sub_825B3890.

Header (big-endian):
  0x00 'TXRC'  0x04 key[4]  0x08 u32 file_count
  0x0C u32 files_off       -> file_count * (u16 category_count, u16 first_category)
  0x10 u32 categories_off  -> (u16 string_count, u16 first_string) per category
  0x14 u32 strings_off     -> u32 per string: length << 22 | offset (from data_off)
  0x18 u32 data_off
String bytes at absolute position p are masked:
  plain = cipher ^ ((int8(key[3]) * (p // 3) + int8(key[p % 3])) & 0xFF)
Strings are UTF-8 (text uses \\n for line breaks); the game appends the terminating NUL.
"""
import struct


def _s8(b):
    return b - 256 if b > 127 else b


def _mask(key, p):
    return (_s8(key[3]) * (p // 3) + _s8(key[p % 3])) & 0xFF


def _header(blob):
    if len(blob) < 0x1C or blob[:4] != b"TXRC":
        raise ValueError("not a TXRC file")
    return (blob[4:8],) + struct.unpack_from(">5I", blob, 8)


def _string(blob, key, strs_off, data_off, s):
    e = struct.unpack_from(">I", blob, strs_off + 4 * s)[0]
    length, pos = e >> 22, (e & 0x3FFFFF) + data_off
    if pos + length > len(blob):
        raise ValueError("damaged TXRC (a string lies past the file)")
    return bytes(blob[pos + i] ^ _mask(key, pos + i) for i in range(length)).decode("utf-8", "replace")


def read(blob):
    """Returns (key, files) where files[f][category] is a list of str.
    (a file from elsewhere: every count is checked against the file, and the strings read are capped
    by its size, so a small damaged file cannot make this hold or decode gigabytes)"""
    key, n_files, files_off, cats_off, strs_off, data_off = _header(blob)
    if files_off + 4 * n_files > len(blob):
        raise ValueError("damaged TXRC (%d files)" % n_files)
    files, work, decoded = [], 0, 0
    for f in range(n_files):
        n_cat, first_cat = struct.unpack_from(">HH", blob, files_off + 4 * f)
        if cats_off + 4 * (first_cat + n_cat) > len(blob):
            raise ValueError("damaged TXRC (categories past the file)")
        cats = []
        for c in range(first_cat, first_cat + n_cat):
            n_str, first_str = struct.unpack_from(">HH", blob, cats_off + 4 * c)
            if strs_off + 4 * (first_str + n_str) > len(blob):
                raise ValueError("damaged TXRC (strings past the file)")
            work += n_str + 1
            if work > len(blob):
                raise ValueError("damaged TXRC (more strings than the file can hold)")
            strings = []
            for s in range(first_str, first_str + n_str):
                decoded += struct.unpack_from(">I", blob, strs_off + 4 * s)[0] >> 22   # (its length, before decoding)
                if decoded > 4 * len(blob) + 65536:
                    raise ValueError("damaged TXRC (its strings repeat far more text than the file holds)")
                strings.append(_string(blob, key, strs_off, data_off, s))
            cats.append(strings)
        files.append(cats)
    return key, files


def read_group(blob, file, category, limit):
    """Just files[file][category], at most `limit` strings ([] when the file has no such category)."""
    key, n_files, files_off, cats_off, strs_off, data_off = _header(blob)
    if file >= n_files or files_off + 4 * (file + 1) > len(blob):
        return []
    n_cat, first_cat = struct.unpack_from(">HH", blob, files_off + 4 * file)
    if category >= n_cat or cats_off + 4 * (first_cat + category + 1) > len(blob):
        return []
    n_str, first_str = struct.unpack_from(">HH", blob, cats_off + 4 * (first_cat + category))
    n_str = min(n_str, limit)
    if strs_off + 4 * (first_str + n_str) > len(blob):
        raise ValueError("damaged TXRC (strings past the file)")
    return [_string(blob, key, strs_off, data_off, s) for s in range(first_str, first_str + n_str)]


def write(files, key=b"\xcd\xcf\x71\x3d"):
    """Build a TXRC from files[f][category] -> [str]. Layout mirrors the shipped files."""
    n_files = len(files)
    cats = [c for f in files for c in f]
    strings = [s for c in cats for s in c]
    files_off = 0x20
    cats_off = files_off + ((4 * n_files + 15) & ~15)
    strs_off = cats_off + ((4 * len(cats) + 15) & ~15)
    data_off = strs_off + ((4 * len(strings) + 15) & ~15)
    out = bytearray(data_off)
    out[0:4] = b"TXRC"
    out[4:8] = key
    struct.pack_into(">5I", out, 8, n_files, files_off, cats_off, strs_off, data_off)
    ci = 0
    for f, fcats in enumerate(files):
        struct.pack_into(">HH", out, files_off + 4 * f, len(fcats), ci)
        ci += len(fcats)
    si = 0
    for c, cstrings in enumerate(cats):
        struct.pack_into(">HH", out, cats_off + 4 * c, len(cstrings), si)
        si += len(cstrings)
    data = bytearray()
    for i, s in enumerate(strings):
        raw = s.encode("utf-8")
        if len(raw) >= 1 << 10:
            raise ValueError("string too long")
        struct.pack_into(">I", out, strs_off + 4 * i, len(raw) << 22 | len(data))
        pos0 = data_off + len(data)
        data += bytes(b ^ _mask(key, pos0 + j) for j, b in enumerate(raw))
    out += data
    out += b"\0" * ((-len(out)) & 15)
    return bytes(out)
