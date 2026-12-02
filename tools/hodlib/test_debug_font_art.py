"""The debug-draw art (hodlib/debug_font_art.py, resource recipe kind debug-font-art; HITBOX_OVERLAY_DESIGN.md §1):
written into a synthetic copy of the game's effect sprite container (test_ooe_glyphs.template_files), read back, the
block and glyph pixels on the page, the recipe's outputs and their game paths.
Run: py -3 tools/hodlib/test_debug_font_art.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from hodlib import debug_font_art as dfa, ooe_glyphs as og, resrecipes, sotn_sprites as ss  # noqa: E402
from test_ooe_glyphs import reader_over, template_files  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def main():
    frames, pages, palette = dfa.layout()
    check(len(frames) == 127 and frames[0] == [(0, 0, 0, 0, 0, 8, 8, 0)] and frames[32] == [] and frames[1] == [],
          "layout: frame 0 the 8x8 block, 1-31 and space empty, 127 frames")
    page = pages[0]
    check(all(page[v * og.PAGE + u] == 1 for v in range(8) for u in range(8)), "layout: the block is white (index 1)")
    x, y = frames[ord("T")][0][3:5]
    check([page[y * og.PAGE + x + c] for c in range(5)] == [1] * 5 and page[(y + 1) * og.PAGE + x + 2] == 1 and
          page[(y + 1) * og.PAGE + x] == 0, "layout: T's top row and stem")
    check(frames[ord("a")] != frames[ord("A")] and dfa.glyph_rows(ord("a")) == dfa.glyph_rows(ord("A")),
          "layout: lower case has its own frame with the upper case glyph")
    check(all(dfa.glyph_rows(k) for k in range(33, 127)), "layout: every printable ASCII code has a glyph")
    check(palette[0] == (0, 0, 0) and palette[1] == (31, 31, 31) and len(palette) == 16, "layout: 5-bit white at 1")
    read = reader_over(template_files())
    out = dfa.files(read)
    check(set(out) == set(dfa.OUTPUTS), "files: the sprite, its page and palette")
    doc = ss.OpdDoc(out["p_dbg00.opd"])
    check(len(doc.frames) == 127 and len(doc.frame_parts(0)) == 1 and len(doc.frame_parts(32)) == 0 and
          len(doc.frame_parts(ord("Z"))) == 1, "files: the sprite reads back with its frames")
    check(doc.palette == "c_dbg00.col" and [t for t in doc.textures] == [ss.texture_entry("f_dbg00.csr")],
          "files: the sprite names its own page and palette")
    # the recipe kind
    check(resrecipes.CAPABILITY.get("debug-font-art") == "sprite-edit", "recipe: capability sprite-edit")
    check(resrecipes.parse("debug-font-art", {}) == {}, "recipe: takes no params")
    try:
        resrecipes.parse("debug-font-art", {"x": 1})
        check(False, "recipe: params refused")
    except resrecipes.RecipeError:
        check(True, "recipe: params refused")
    check(all(resrecipes.output("debug-font-art", {}, n) == ("file", "data/opd/skill/dbg/" + n, True)
              for n in dfa.OUTPUTS), "recipe: new game files in data/opd/skill/dbg/")
    made = resrecipes.run("debug-font-art", {}, None, read)
    check(made == out, "recipe: run makes the same bytes")
    print("%d failed" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
