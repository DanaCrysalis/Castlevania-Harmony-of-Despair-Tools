"""Draw the Speed Boots item icon (16x16 RGBA, the Jump Boots' boot with two red arrows pointing forward) and an 8x preview.

    .venv/Scripts/python.exe -I tools/modloader/builtin/speed-boots/draw_icon.py <icon.png> [<preview.png>]

The Enhanced Level Editor Features mod carries the result (speed_boots_icon.png, next to this file); the Mod Loader's
item-icon-art recipe puts it into a free cell of the player's own item icon sheet (hodlib/item_icons.py).
"""
import sys

from PIL import Image

K = (24, 16, 16, 255)      # outline
B = (150, 70, 30, 255)     # boot leather
L = (205, 120, 60, 255)    # leather highlight
S = (70, 40, 25, 255)      # sole
W = (235, 220, 150, 255)   # cuff
A = (215, 35, 35, 255)     # arrow (red)
H = (255, 175, 160, 255)   # arrow highlight
P = {"K": K, "B": B, "L": L, "S": S, "W": W, "A": A, "H": H, ".": None}
ARROW = [  # (one arrow pointing right, 8 wide)
    ".....A..",
    ".....AA.",
    "AHHHHAAA",
    ".....AA.",
    ".....A..",
]
ART = [
    "........" + ARROW[0],
    "........" + ARROW[1],
    "........" + ARROW[2],
    "........" + ARROW[3],
    "..KKKKK." + ARROW[4],
    ".KWWWWWK........",
    ".KBLLBBK" + ARROW[0],
    ".KBLBBBK" + ARROW[1],
    ".KBLBBBK" + ARROW[2],
    ".KBLBBBK" + ARROW[3],
    ".KBLBBBKKKK" + ARROW[4][3:],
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
