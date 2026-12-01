"""Draw the Jump Boots item icon (16x16 RGBA, a boot with two up arrows) and an 8x preview.

    .venv/Scripts/python.exe -I tools/modloader/builtin/jump-boots/draw_icon.py <icon.png> [<preview.png>]

The Enhanced Level Editor Features mod carries the result (jump_boots_icon.png, next to this file); the Mod Loader's
item-icon-art recipe puts it into a free cell of the player's own item icon sheet (hodlib/item_icons.py).
"""
import sys

from PIL import Image

K = (24, 16, 16, 255)      # outline
B = (150, 70, 30, 255)     # boot leather
L = (205, 120, 60, 255)    # leather highlight
S = (70, 40, 25, 255)      # sole
W = (235, 220, 150, 255)   # cuff
A = (30, 150, 230, 255)    # arrow
H = (230, 255, 255, 255)   # arrow highlight
P = {"K": K, "B": B, "L": L, "S": S, "W": W, "A": A, "H": H, ".": None}
ART = [
    "........A....A..",
    ".......AHA..AHA.",
    "......AAHAAAAHAA",
    "........H....H..",
    "..KKKKK.A....A..",
    ".KWWWWWKA....A..",
    ".KBLLBBK........",
    ".KBLBBBK........",
    ".KBLBBBK........",
    ".KBLBBBK........",
    ".KBLBBBKKKK.....",
    ".KBLBBBBBBBKK...",
    ".KBLLLBBBBBBBK..",
    ".KBBBBBBBBBBBBK.",
    ".KSSSSSSSSSSSSK.",
    "..KKKKKKKKKKKK..",
]


def draw():
    assert len(ART) == 16 and all(len(r) == 16 for r in ART)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(ART):
        for x, ch in enumerate(row):
            if P[ch]:
                img.putpixel((x, y), P[ch])
    return img


if __name__ == "__main__":
    im = draw()
    im.save(sys.argv[1])
    if len(sys.argv) > 2:
        im.resize((128, 128), Image.NEAREST).save(sys.argv[2])
