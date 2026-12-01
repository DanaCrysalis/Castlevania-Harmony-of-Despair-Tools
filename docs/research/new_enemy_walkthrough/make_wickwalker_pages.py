"""Draws the Wickwalker, the example brand-new enemy of NEW_ENEMY_WALKTHROUGH.md (original pixel art, PIL only).

  python make_wickwalker_pages.py            (writes next to this script)

The Wickwalker is made from R. Fish Man (DLL_FCfishman, Origins) in the Enemy Maker, so its art must fit that base's
single sprite page, f_FCfishman.csr: 128x128 pixels, 4 bits a pixel (colour numbers 0-15, 0 = transparent), one
16-colour palette row (row 0). The frames are fixed by the base's animation data (p_FCfishman.opd):

  frame 0 "walk"    16x32 at (0, 0)    animation 0 "walk" = frames 0, 1
  frame 1 "walk"    16x32 at (16, 0)   animation 1 "jump" = frame 0
  frame 2 "attack"  16x32 at (32, 0)   animation 2 "attack" = frame 2
  frame 3 "fire"     8x8  at (48, 0)   animation 3 "fire" = frame 3
  frame 4 "shibuki" 16x16 at (48, 16)  animation 4 "shibuki" (a splash) = frame 4

Each frame's pivot (where it stands) is the middle of its bottom edge; the art faces LEFT (the game mirrors it).

Writes:
  f_FCfishman_wickwalker.png   the page to upload (indexed, 128x128, palette = the Wickwalker's colours)
  wickwalker_palette.txt       the 15 colours to set in the Enemy Maker's Colours swatches (row 0, colours 1-15)
  wickwalker_frames_x6.png     the frames enlarged, for the guide
  wickwalker_portrait.png      a Monster Compendium picture (the game fits it into 384x272)
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# Colour numbers (the page's indices) and the Wickwalker's colours for them.
PALETTE = [
    ("transparent", None),          # 0  never drawn
    ("outline", "#1c1224"),         # 1  O
    ("wax shade", "#a8875a"),       # 2  w
    ("wax", "#e2cc98"),             # 3  m
    ("wax light", "#fff4d6"),       # 4  l
    ("wick", "#3b2a22"),            # 5  k
    ("flame red", "#c8281c"),       # 6  r
    ("flame orange", "#f27a1a"),    # 7  o
    ("flame yellow", "#ffd23c"),    # 8  y
    ("flame core", "#fffbd0"),      # 9  W
    ("eye", "#3a0c46"),             # 10 e
    ("brass dark", "#7a4a18"),      # 11 b
    ("brass", "#c99032"),           # 12 B
    ("brass light", "#f6d676"),     # 13 h
    ("leg wax", "#8a6a44"),         # 14 d
    ("ember", "#ff4a2a"),           # 15 s
]
CH = {".": 0, "O": 1, "w": 2, "m": 3, "l": 4, "k": 5, "r": 6, "o": 7, "y": 8, "W": 9, "e": 10,
      "b": 11, "B": 12, "h": 13, "d": 14, "s": 15}

# ---- the parts the frames share (16 wide)
FLAME_A = [            # flame head, tip leaning right
    "................",
    ".........O......",
    "........OrO.....",
    ".......OroO.....",
    "......OrooO.....",
    ".....OroyyoO....",
    ".....OoyyyoO....",
    "....OoyyWyyoO...",
    "....OyeeWWyoO...",
    "....OyeWWWyoO...",
    "....OoyWWWyoO...",
    "....OoyyyyyoO...",
    ".....OoyyyoO....",
    "......OokoO.....",
]
FLAME_B = [            # flame head, tip leaning left (the flicker)
    "................",
    "......O.........",
    ".....OrO........",
    ".....OorO.......",
    ".....OoorO......",
    "....OoyyorO.....",
    "....OoyyyoO.....",
    "....OoyyWyyoO...",
    "....OyeeWWyoO...",
    "....OyeWWWyoO...",
    "....OoyWWWyoO...",
    "....OoyyyyyoO...",
    ".....OoyyyoO....",
    "......OokoO.....",
]
BODY = [               # the candle and its brass drip-cup
    "....OOOOkOOO....",
    "...OlllmmmmwO...",
    "...OlmlmmmmwwO..",
    "...OlmlmmmmwwO..",
    "...OlmmmmmmwO...",
    "...OlmmmmmwwO...",
    "...OllmmmmwwO...",
    ".OOOOOOOOOOOOOO.",
    ".OhhBBBBBBBbbbO.",
    "..OhBBBBBBbbbO..",
    "...ObbbbbbbbO...",
    "....OOOOOOOO....",
]
LEGS_STRIDE = [
    "....OmdO.OmdO...",
    "...OmdO...OmdO..",
    "...OmdO...OmdO..",
    "..OmdO.....OmdO.",
    "..OmmdO....OmmdO",
    "..OOOOO....OOOOO",
]
LEGS_TOGETHER = [
    "....OmdO.OmdO...",
    "....OmdO.OmdO...",
    "....OmdO.OmdO...",
    "...OmmdOOmmdO...",
    "...OOOOOOOOOO...",
]

WALK_A = FLAME_A + BODY + LEGS_STRIDE                  # 14 + 12 + 6 = 32 rows
WALK_B = ["................"] + FLAME_B + BODY + LEGS_TOGETHER   # bobs 1 px down: 1 + 14 + 12 + 5 = 32 rows

ATTACK = [             # rears back, the flame flares and spits toward the left
    "................",
    "................",
    "................",
    "................",
    "..........O.....",
    "......O..OrO....",
    ".....OrO.OroO...",
    ".....OroOoyorO..",
    "....OoyyoyyyoO..",
    "...OoyyyyWyyyoO.",
    "..OoyyyWWWWyyoO.",
    "sOOyeeeWWWWWyoO.",
    "ssOyyyWWWWWWyoO.",
    "sOOoyyWWWWWyyoO.",
    "..OoyyyyWWyyyoO.",
    "...OoooyyyyyooO.",
    "....OOOookooOO..",
    ".....OOOOkOOOO..",
    "....OlllmmmmwwO.",
    "....OlmlmmmmwwO.",
    "....OlmmmmmmwwO.",
    "....OllmmmmmwwO.",
    "..OOOOOOOOOOOOOO",
    "..OhhBBBBBBBbbbO",
    "...OhBBBBBBbbbO.",
    "....ObbbbbbbbO..",
    ".....OOOOOOOO...",
    "....OmdO..OmdO..",
    "...OmdO....OmdO.",
    "..OmdO......OmdO",
    ".OmmdO.....OmmdO",
    ".OOOOO.....OOOOO",
]
EMBER = [              # 8x8: its own "fire" frame
    "........",
    "...OO...",
    "..OrrO..",
    ".OoyyoO.",
    ".OyWWyO.",
    ".OoyyoO.",
    "..OooO..",
    "...OO...",
]
SPLAT = [              # 16x16: its "shibuki" frame, here a splash of hot wax
    "................",
    "................",
    "......O.........",
    ".....OlO....O...",
    "..O..OmO...OlO..",
    ".OlO.OmO...OmO..",
    ".OmO..O..O..O...",
    "..O.....OlO.....",
    "...OO..OmmmO....",
    "..OlmOOmmmmwO...",
    ".OlmmmmmmmmwwO..",
    "OlmmmmmmmmmmwwO.",
    "OwwwwwwwwwwwwwO.",
    ".OOOOOOOOOOOOO..",
    "................",
    "................",
]

# frame name -> (picture, x, y on the page, width, height)
FRAMES = [("walk 1", WALK_A, 0, 0, 16, 32), ("walk 2", WALK_B, 16, 0, 16, 32), ("attack", ATTACK, 32, 0, 16, 32),
          ("fire", EMBER, 48, 0, 8, 8), ("shibuki", SPLAT, 48, 16, 16, 16)]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def page():
    """The 128x128 indexed page."""
    img = Image.new("P", (128, 128), 0)
    for name, rows, x0, y0, w, h in FRAMES:
        assert len(rows) == h, "%s: %d rows, not %d" % (name, len(rows), h)
        for y, row in enumerate(rows):
            assert len(row) == w, "%s row %d: %d wide, not %d" % (name, y, len(row), w)
            for x, c in enumerate(row):
                img.putpixel((x0 + x, y0 + y), CH[c])
    pal = []
    for _, h in PALETTE:
        pal += list(rgb(h)) if h else [0, 0, 0]
    img.putpalette(pal + [0, 0, 0] * (256 - len(PALETTE)))
    return img


def rgba_of(img):
    out = img.convert("RGBA")
    px = out.load()
    src = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y] == 0:
                px[x, y] = (0, 0, 0, 0)
    return out


def main():
    pg = page()
    pg.save(os.path.join(HERE, "f_FCfishman_wickwalker.png"), transparency=0)
    with open(os.path.join(HERE, "wickwalker_palette.txt"), "w", encoding="utf-8") as f:
        f.write("# Enemy Maker > Colours, row 0: colour number, colour, what it is for\n")
        for i, (what, h) in enumerate(PALETTE):
            if h:
                f.write("%2d %s %s\n" % (i, h, what))
    rgba = rgba_of(pg)
    # the frames side by side, 6x, on a dark castle-wall colour
    z = 6
    sheet = Image.new("RGBA", ((16 + 4) * 3 * z + (8 + 4) * z + 16 * z + 8 * z, 32 * z + 8 * z), (34, 30, 44, 255))
    x = 4 * z
    for name, rows, x0, y0, w, h in FRAMES:
        cell = rgba.crop((x0, y0, x0 + w, y0 + h)).resize((w * z, h * z), Image.NEAREST)
        sheet.alpha_composite(cell, (x, 4 * z + (32 - h) * z))
        x += (w + 4) * z
    sheet.save(os.path.join(HERE, "wickwalker_frames_x6.png"))
    # a compendium picture: walk frame 1 at 7x on a candle-lit background
    por = Image.new("RGB", (384, 272), (24, 18, 30))
    d = ImageDraw.Draw(por)
    for r, col in ((150, (44, 30, 40)), (110, (62, 40, 44)), (70, (88, 54, 44))):
        d.ellipse((192 - r, 120 - r, 192 + r, 120 + r), fill=col)
    d.rectangle((0, 236, 384, 272), fill=(40, 32, 46))
    d.line((0, 236, 384, 236), fill=(70, 58, 80), width=2)
    big = rgba.crop((0, 0, 16, 32)).resize((16 * 7, 32 * 7), Image.NEAREST)
    por.paste(big, (192 - 8 * 7, 236 - 32 * 7), big)
    por.save(os.path.join(HERE, "wickwalker_portrait.png"))
    print("wrote the page, palette, frames sheet and portrait to", HERE)


if __name__ == "__main__":
    main()
