"""The Enemy Maker's "Preview in game" room: a test room of hodlib/aiscenarios.py (the same rooms the AI page's preview
simulates) turned into a level in the editor's project format (the format the editor saves and Play installs), drawn
with real tiles of a library stage.

  room(layout, distance, facing) -> an aiscenarios room ("toward" / "away" for its face)
  build(entry, look, room, tiles, back, enemy_y) -> project (id "__playtest__": Play's copy, chapter 32)

The room is never a user project: it goes to Play as its copy (chapterpack.EDITOR_TEST_ID) and a copy is kept at
work/enemy_preview/__enemypreview__.json (PREVIEW_PATH) for a look, never under projects/.
"""
import base64
import json
import os

import numpy as np

from . import aiscenarios, chapterpack

NAME = "__enemypreview__"
TILE_STAGE = "stage00_00"     # Chapter 1's tiles (as the older "Test in game" room)
PREVIEW_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "work", "enemy_preview", NAME + ".json")
ROOM = 0x0100                 # (room 1 everywhere: the collision word's high byte)
FG_SET, BG_FLAG = 1 << 24, 0x800000   # (the project's tile words: tileset 1; the background layer's mark)
OPEN, SOLID = 0x00, 0x03
CODES = {OPEN, SOLID, 0x21, 0x41, 0x45, 0x81, 0xA1, 0xA5, 0x85}   # (what the rooms use, and a jump-through platform)
PLAYERS = 6
PLAYER_SPREAD = (0, -12, -24, 12, -36, 24)   # px around the player's x for the six starts (on the same floor only)
FACINGS = ("toward", "away")


class RoomError(ValueError):
    pass


def room(layout, distance=None, facing="toward"):
    """An aiscenarios room for the preview: layout one of aiscenarios.SCENARIO_IDS, distance in px (clamped by
    aiscenarios.build), facing "toward" the player or "away"."""
    if layout not in aiscenarios.SCENARIO_IDS:
        raise RoomError("unknown layout %r (one of %s)" % (layout, ", ".join(aiscenarios.SCENARIO_IDS)))
    if facing not in FACINGS:
        raise RoomError("facing must be toward or away")
    r = aiscenarios.build(layout, aiscenarios.DIST_DEFAULT if distance is None else distance)
    toward = -1 if r["player"]["x"] < r["enemy"]["x"] else 1
    r["face"] = toward if facing == "toward" else -toward
    return r


def _dark_filler(stage_dir, tile):
    """True when background tile `tile` of the stage is an opaque, all but black filler (Chapter 1's commonest background
    tile is one: drawn on every open cell, it hid the stage's far picture and the room showed black in the game)."""
    try:
        from PIL import Image
        with Image.open(os.path.join(stage_dir, "tiles_bg.png")) as im:
            per_row = im.width // 16
            r, c = divmod(int(tile), per_row)
            px = np.asarray(im.convert("RGBA").crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)), dtype=np.float32)
    except (OSError, ValueError, ZeroDivisionError):
        return False
    return px.size > 0 and px[..., 3].min() == 255 and px[..., :3].max() < 24


def pick_tiles(stage_dir):
    """{collision code: fg tile} and the background tile of a library stage: for each code the scenarios use, the
    commonest tile drawn on cells of that code (solid: on floor tops, not the dark filler inside walls); a code the
    stage never draws falls back to the solid tile. The background tile is the stage's commonest one unless that is a
    black filler (_dark_filler): then 0, no background tiles, so the stage's far picture (the level's "far") shows."""
    from . import room_prefabs
    meta = json.load(open(os.path.join(stage_dir, "stage.json")))
    fg, bg, hit = room_prefabs._stage_cells(stage_dir, meta)
    code = hit & 0xFF

    def commonest(mask):
        vals, counts = np.unique(fg[mask & (fg != 0)], return_counts=True)
        return int(vals[np.argmax(counts)]) if len(vals) else 0
    solid = code == SOLID
    surface = solid.copy()
    surface[1:] &= ~solid[:-1]
    surface[0] = False
    tiles = {SOLID: commonest(surface)}
    for c in sorted(CODES - {OPEN, SOLID}):
        tiles[c] = commonest(code == c) or tiles[SOLID]
    vals, counts = np.unique(bg[~solid & (bg != 0)], return_counts=True)
    back = int(vals[np.argmax(counts)]) if len(vals) else 0
    if back and _dark_filler(stage_dir, back):
        back = 0
    return tiles, back


def layers(rm, tiles, back):
    """(fg, bg, hit) arrays of a room: its collision codes in room 1, the code's tile on every non-open cell, the
    background tile on every cell that is not solid (none when `back` is 0: the far picture shows there)."""
    g = np.array(rm["cells"], dtype=np.uint16)
    if g.ndim != 2 or not set(np.unique(g).tolist()) <= CODES:
        raise RoomError("the room has cells this level can't draw: %s" % sorted(set(np.unique(g).tolist()) - CODES))
    hit = (ROOM | g).astype("<u2")
    fg = np.zeros(g.shape, "<u4")
    for c, t in tiles.items():
        if t:
            fg[g == c] = FG_SET | t
    bg = np.where((g != SOLID) & bool(back), FG_SET | BG_FLAG | back, 0).astype("<u4")
    return fg, bg, hit


def player_starts(rm):
    """The six player starts (set-file words: x = px << 1 | 1 facing right, y = feet px, 1 above the floor's top): around
    the room's player x, only where the floor is the player's own (else on the player's x)."""
    g = aiscenarios.grid_of(rm)
    x0, floor = int(rm["player"]["x"]), int(rm["player"]["floor"])
    face = 1 if rm["enemy"]["x"] >= x0 else 0
    out = []
    for dx in PLAYER_SPREAD:
        x = x0 + dx
        if not (8 <= x < rm["cols"] * aiscenarios.CELL - 8) or g.surface(x) != floor or g.surface(x - 4) != floor                 or g.surface(x + 4) != floor:
            x = x0
        out.append([(x << 1) | face, floor - 1])
    return out[:PLAYERS]


def enemy_place(rm, enemy_y):
    """(x word, y) of the enemy at the room's enemy x, facing as the room's face says; y from enemy_y(its floor's top)."""
    return (int(rm["enemy"]["x"]) << 1) | (1 if rm["face"] > 0 else 0), int(enemy_y(int(rm["enemy"]["floor"])))


def build(entry, look, rm, tiles, back, enemy_y, title=""):
    """Play's copy of the preview room: `entry` the level's custom_enemies entry (enemylib.to_level), `look` its
    enemy_art pair or None, `rm` a room (room() / aiscenarios.build), `tiles`/`back` from pick_tiles, `enemy_y(floor)`
    the enemy's y on a floor whose top row is at that px (flyers stand higher: enemymaker.arena_enemy_y)."""
    entry = dict(entry, id="e1")
    # (never smaller than the game's view, 120 x 68 cells: aiscenarios builds its rooms so; a smaller level shows in a
    # corner of the screen, under the HUD, and its camera jumps)
    if rm["cols"] < aiscenarios.MIN_COLS or rm["rows"] < aiscenarios.ROWS:
        raise RoomError("the room is smaller than the game's view (%dx%d cells, at least %dx%d)"
                        % (rm["cols"], rm["rows"], aiscenarios.MIN_COLS, aiscenarios.ROWS))
    fg, bg, hit = layers(rm, tiles, back)
    x, y = enemy_place(rm, enemy_y)
    pl = {"players": player_starts(rm), "player_floats": "", "spawners": [], "gimmicks": [],
          "enemies": [{"x": x, "y": y, "name": "@e1", "flags": 0, "params": "0000000000000000"}]}
    proj = {"name": chapterpack.EDITOR_TEST_ID, "id": chapterpack.EDITOR_TEST_ID,
            "title": title or ("Enemy preview: %s (%s)" % (entry.get("name", "enemy"), rm["name"])),
            "width": rm["cols"], "height": rm["rows"], "tilesets": [TILE_STAGE],
            "fg": base64.b64encode(fg.tobytes()).decode(), "bg": base64.b64encode(bg.tobytes()).decode(),
            "hit": base64.b64encode(hit.tobytes()).decode(),
            "far": TILE_STAGE, "far_image": "", "bgm": "BGM_1_1", "bgm_boss": "BGM_1_B1", "area": 0, "flag34": 0,
            "boss_room": 0, "normal": pl, "hard": json.loads(json.dumps(pl)), "format": 3, "custom_enemies": [entry],
            "package": chapterpack.EDITOR_PACKAGE, "chapter": chapterpack.EDITOR_CHAPTER,
            "stage": "stage%02d_99" % chapterpack.EDITOR_PACKAGE}
    if look:
        proj["enemy_art"] = {look[0]: look[1]}
    return proj


def keep_copy(proj, path=PREVIEW_PATH):
    """The room as it went to Play, kept under work/ (never projects/: it must not show among the user's levels)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(proj, f)
    os.replace(tmp, path)
    return path
