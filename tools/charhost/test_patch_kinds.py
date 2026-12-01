"""The imm16 patch kind and the weapon art "publish" map (CHARACTER_HOST_DESIGN.md §12; Shanoa's two gaps,
SHANOA_TEMPLATE_RE §6.2 and §10.2).

  .venv/Scripts/python.exe -I tools/charhost/test_patch_kinds.py
Always: the schema refusals of both; seat_patches with and without the per-build value (the seat's value, the
package's weapon index, a value too big for the immediate); template.host_values; build.host_key holding the value
only for a template that needs it; playerhost.host_values reading a package's weapon table header; weapon_art's
published names and host-weapon-art's outputs. With the development checkout's game (skipped cleanly without it):
the Shanoa clone at seats 13 and 14 with weapon index 151 (the six compares hold 151, the fingerprints still hold, the
build refuses a too-big value), and host-weapon-art copying p_rap0b.opd's bytes as p_wp0b.opd.
"""
import copy
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
import template as T  # noqa: E402
import build as B  # noqa: E402

FAILS = []
SITES = [0x11700, 0x11750, 0x119B4, 0x11A04, 0x11BFC, 0x11C48]


def check(ok, what):
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def refused(t, mutate, text, what):
    c = copy.deepcopy(t)
    mutate(c)
    errs = T.validate(c)
    hit = [e for e in errs if text in e]
    check(bool(hit), "refused: %s (%s)" % (what, hit[0] if hit else "got: %s" % ("; ".join(errs) or "valid")))


def patch(t, name):
    return next(p for p in t["patches"] if p["name"] == name)


def art(t):
    return t["equipment"]["weapon"]["art"]


def schema(t):
    print("-- the imm16 kind and the art publish map in the schema")
    check(T.validate(t) == [] and patch(t, "own_weapon")["kind"] == "imm16",
          "shanoa.json passes with its imm16 patch and published art")
    refused(t, lambda c: patch(c, "own_weapon").update(value="weapon"), "own_weapon value", "an unknown value")
    refused(t, lambda c: patch(c, "own_weapon").update(stock="4e800020"), "own_weapon stock", "a word that isn't cmplwi/cmpwi/li")
    refused(t, lambda c: patch(c, "own_weapon").update(stock="2b0b0f"), "own_weapon stock", "a short stock word")
    refused(t, lambda c: patch(c, "own_weapon")["rvas"].append("0x11700"), "each once", "a site listed twice")
    refused(t, lambda c: patch(c, "own_weapon")["rvas"].append("0x11702"), "not word-aligned", "an unaligned site")
    refused(t, lambda c: patch(c, "own_weapon")["rvas"].append("0x2000"), "lies in the code", "a site outside the code")
    refused(t, lambda c: patch(c, "own_weapon").pop("used_by"), "own_weapon", "no reader named")
    refused(t, lambda c: patch(c, "own_weapon")["rvas"].append("0x11138"), "overlaps patch id", "a site on the id function")
    refused(t, lambda c: art(c)["publish"].update({"p_wp0c.opd": "p_rap0b.opd"}), "published twice", "one file published twice")
    refused(t, lambda c: art(c).update(publish={"p_wp0b.opd": "f_rap0b.csr"}), "same kind", "an .opd name for a .csr")
    refused(t, lambda c: art(c).update(publish={"p_rap0c.opd": "p_rap0b.opd"}), "a p_/f_/c_wpNN name",
            "a published name that isn't p_wpNN")
    refused(t, lambda c: art(c).update(publish={}), "sprite id 0x0B's p_wp0b.opd", "no publish: no p_wp0b.opd")
    refused(t, lambda c: art(c)["files"].pop("f_rap0b.csr"), "f_rap0b.csr not published",
            "the renamed .opd's own page missing")
    refused(t, lambda c: art(c)["files"].update({"x_rap0b.opd": "0" * 64}), "game file", "a file name of no art kind")
    soma = T.load("soma")
    check(T.validate(soma) == [] and "publish" not in art(soma), "soma's art (no publish) still passes")


def values(t):
    print("-- seat_patches, host_values, host_key")
    check(T.host_values(t) == ["package_weapon_index"] and T.host_values(T.load("soma")) == [] and
          T.host_values(T.load("charlotte")) == [], "host_values: Shanoa needs the package's weapon index, the others nothing")
    ps = [p for p in T.seat_patches(t, 13, 0x85700000, {"package_weapon_index": 151}) if p["name"].startswith("own_weapon")]
    check([p["rva"] for p in ps] == SITES and all(p["stock"] == bytes.fromhex("2b0b000f") and
                                                  p["new"] == bytes.fromhex("2b0b0097") for p in ps),
          "with index 151: the six cmplwi r11,0xF become cmplwi r11,0x97")
    ps0 = [p for p in T.seat_patches(t, 13, 0x85700000) if p["name"].startswith("own_weapon")]
    check(all(p["new"] == p["stock"] for p in ps0) and len(ps0) == 6, "without the value: the stock words stay")
    try:
        T.seat_patches(t, 13, 0x85700000, {"package_weapon_index": 0x10000})
        check(False, "a value past cmplwi's 16 bits refused (no error)")
    except T.TemplateError as e:
        check("doesn't fit" in str(e), "a value past cmplwi's 16 bits refused (%s)" % e)
    c = copy.deepcopy(t)
    patch(c, "own_weapon").update(value="seat", stock="2c0b000f")   # (cmpwi r11,15; the seat's value)
    ps = [p for p in T.seat_patches(c, 14, 0x85900000) if p["name"].startswith("own_weapon")]
    check(all(p["new"] == bytes.fromhex("2c0b000e") for p in ps), "value seat: cmpwi takes the seat (14)")
    c2 = copy.deepcopy(c)
    patch(c2, "own_weapon").update(value="package_weapon_index")
    try:
        T.seat_patches(c2, 13, 0x85700000, {"package_weapon_index": 0x8000})
        check(False, "a value past cmpwi's signed range refused (no error)")
    except T.TemplateError as e:
        check("doesn't fit" in str(e), "a value past cmpwi's signed range refused")
    k1, k2, k0 = (B.host_key(t, 13, {"package_weapon_index": 151}), B.host_key(t, 13, {"package_weapon_index": 152}),
                  B.host_key(t, 13))
    soma = T.load("soma")
    check(len({k1, k2, k0}) == 3 and B.host_key(soma, 13) == B.host_key(soma, 13, {"package_weapon_index": 151}),
          "host_key: Shanoa's holds the weapon index, Soma's ignores it")


def package_values(t):
    print("-- playerhost.host_values: the installed package's weapon table")
    from hodlib import playerhost
    d = tempfile.mkdtemp(prefix="hostvals_")
    try:
        check(playerhost.host_values(t, d) == {} and playerhost.host_values(t, None) == {},
              "no weapon table (or no folder): no value")
        os.makedirs(os.path.join(d, "data", "item"))
        with open(os.path.join(d, "data", "item", "weaponset_dlc40.dat"), "wb") as f:
            f.write(b"WEPN" + struct.pack(">III", 3, 1, 151) + bytes(150) + bytes(4))
        check(playerhost.host_values(t, d) == {"package_weapon_index": 151} and
              playerhost.host_values(T.load("soma"), d) == {},
              "one table: its first index (151); a template that needs none reads nothing")
        info = playerhost.host_info(t, 13, playerhost.host_values(t, d))
        check(info["host_key"] == B.host_key(t, 13, {"package_weapon_index": 151}), "host_info's key holds it")
        with open(os.path.join(d, "data", "item", "weaponset_dlc41.dat"), "wb") as f:
            f.write(b"WEPN" + struct.pack(">III", 3, 1, 152) + bytes(154))
        check(playerhost.host_values(t, d) == {}, "two tables: no value (which row is the character's isn't known)")
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def art_names(t):
    print("-- weapon_art: published names")
    from hodlib import resrecipes
    a = T.weapon_art(t)
    check(a == [("data/opd/weapon/wp/c_rap0b.col", "c_rap0b.col", art(t)["files"]["c_rap0b.col"]),
                ("data/opd/weapon/wp/f_rap0b.csr", "f_rap0b.csr", art(t)["files"]["f_rap0b.csr"]),
                ("data/opd/weapon/wp/p_rap0b.opd", "p_wp0b.opd", art(t)["files"]["p_rap0b.opd"])],
          "shanoa: p_rap0b.opd read, carried as p_wp0b.opd; its page and palette under their own names")
    p = resrecipes.parse("host-weapon-art", {"host": "shanoa"})
    check(resrecipes.output("host-weapon-art", p, "p_wp0b.opd") == ("package", "data/opd/weapon/wp/p_wp0b.opd"),
          "host-weapon-art puts it at data/opd/weapon/wp/p_wp0b.opd")
    try:
        resrecipes.output("host-weapon-art", p, "p_rap0b.opd")
        check(False, "host-weapon-art doesn't make the unpublished name (no error)")
    except resrecipes.RecipeError:
        check(True, "host-weapon-art doesn't make the unpublished name p_rap0b.opd")


def real(t):
    from hodlib import enemyclone, playermodule as pm, resrecipes
    path = T.default_module(t)
    if not path or not os.path.isfile(enemyclone.HODXEX):
        print("skip  Shanoa's module (no game files or no hodxex.exe)")
        return
    with open(path, "rb") as f:
        src = f.read()
    for seat in (13, 14):
        base = pm.seat_constants(seat)["image_base"]
        out, rep = B.clone(t, src, seat, values={"package_weapon_index": 151})
        im = out[struct.unpack_from(">I", out, 8)[0]:]
        ok = all(struct.unpack_from(">I", im, r)[0] == 0x2B0B0097 for r in SITES)
        ok = ok and T.check_image(t, im, image_base=base, seat=seat, values={"package_weapon_index": 151}) == []
        ok = ok and rep["values"] == {"package_weapon_index": 151}
        check(ok, "seat %d's clone with weapon index 151: the six compares hold 0x97, every fingerprint holds" % seat)
    plain, _ = B.clone(t, src, 13)
    im = plain[struct.unpack_from(">I", plain, 8)[0]:]
    check(all(struct.unpack_from(">I", im, r)[0] == 0x2B0B000F for r in SITES), "without a value: the stock compares")
    try:
        B.clone(t, src, 13, values={"package_weapon_index": 70000})
        check(False, "the build refuses a too-big value (no error)")
    except B.HostBuildError as e:
        check("doesn't fit" in str(e), "the build refuses a too-big value (%s)" % e)
    assets = os.path.dirname(os.path.dirname(os.path.dirname(path)))

    def read(p):
        f = os.path.join(assets, "data", *p.split("/"))
        return open(f, "rb").read() if os.path.isfile(f) else None
    made = resrecipes._host_weapon_art(resrecipes.parse("host-weapon-art", {"host": "shanoa"}), read)
    check(sorted(made) == ["c_rap0b.col", "f_rap0b.csr", "p_wp0b.opd"] and made["p_wp0b.opd"] == read("opd/weapon/wp/p_rap0b.opd"),
          "host-weapon-art: p_wp0b.opd is p_rap0b.opd's bytes, f_rap0b.csr and c_rap0b.col beside it")


if __name__ == "__main__":
    tt = T.load("shanoa")
    schema(tt)
    values(tt)
    package_values(tt)
    art_names(tt)
    real(tt)
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
