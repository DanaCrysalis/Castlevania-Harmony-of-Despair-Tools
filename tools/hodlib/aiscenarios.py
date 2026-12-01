"""Small test rooms for the Enemy Maker's AI preview (and its "Preview in game" room), the game's playable characters'
bodies, and the game's own cell collision on a 16 px grid, so the preview's simulation (enemyai.SimHost with a room)
stands, walks, falls, turns and probes as the game does.

Rooms: build(scenario, distance) -> a dict both the preview and the in-game room generator read:
    {"id", "name", "cell": 16, "cols", "rows",
     "cells": [[code, ...] per row, top row first],   # the game's collision bytes (see below)
     "player": {"x", "floor"},                         # px; floor = the top row of the floor under it (y down)
     "enemy": {"x", "floor"},                          # the same for the enemy's start
     "camera": {"w", "h"},                             # the part of the room the game shows at once (see CAMERA)
     "face": -1 / 1}                                   # the enemy's start facing (toward the player by default)
  The player starts on the left, the enemy `distance` px to its right. Cell codes: 0 air, 3 a full block (0x01 floor
  + 0x02 wall/ceiling), 45° slopes 0x41 (down to the right) / 0x45 (up to the right), the two-cell (27°) slopes
  0x81, 0xA1 (down) / 0xA5, 0x85 (up) with full blocks under them. Outside the room counts as a full block (the game's
  cell query answers 3 there), so the room's sides are walls.

Collision: a port of the exe's cell queries (sub_823C31D8 cell, sub_823C2D80 floor, sub_823C2720 / sub_823C2468 walls),
sub_82243B90's points from a box, sub_82243EA8's grounded step (its wall loop and end adjustment, the feet loop, the
slope walking; head points and freezes left out: these rooms are open), and the engines' wall_ahead / ledge_ahead
(tools/enemyai/hodai_game.h), from the parity ports of review rounds 29-38 (ENEMY_AI.md section 4).

Characters (CHARACTERS): each playable character's body box, from its player DLL's box function (the control
object's vt+656, which the main module copies to player+2432..2444 in sub_82445D78 / sub_82447D40; the target point
the enemies see is that box's centre, sub_82448730): l, t, r, b in px from the player's position, y down. Read from
the recompiled DLLs (generated/dll<name>) and their images: the standing box (the second branch; the first is the
crouch). Richter's function has another shape: his box is the same table in his image (-4, -20, 4, 23)."""
import math

CELL = 16
# The close camera: the game draws its 1280x720 picture at 2x when zoomed in (a far view shows twice as much). Not
# measured in a game capture of the close view (unverified); the preview frames this much of the room.
CAMERA = (640, 360)

# (lobby number as tools/dev_unlock_lib.py and the editor's Play list, name, character pack's package number or None,
#  sprite folder under data/opd/player, opd, body box (l, t, r, b), idle animation, walk animation)
CHARACTERS = [
    (0, "Soma", None, "soma", "p_soma.opd", (-4, -40, 4, -1), 0, 1),
    (1, "Alucard", None, "aru", "P_ARU_00.OPD", (-4, -19, 4, 24), 0, 5),
    (2, "Jonathan", None, "tpm", "P_TPM.OPD", (-4, -43, 4, -1), 0, 1),
    (6, "Charlotte", None, "tpf", "p_tpf.opd", (-4, -40, 4, -1), 0, 1),
    (5, "Shanoa", None, "syanoa", "p_rplay.opd", (-4, -43, 4, -1), 0, 1),
    (3, "Julius", 11, "julius", "p_juli.opd", (-4, -40, 4, -1), 0, 1),
    (7, "Yoko", 14, "yoko", "p_yoko.opd", (-4, -40, 4, -1), 0, 1),
    (4, "Richter", 13, "ric", "P_0S_RIC.OPD", (-4, -20, 4, 23), 1, 2),
    (8, "Maria", 12, "maria", "P_2P_0.OPD", (-4, -10, 4, 21), 4, 1),
    (9, "Simon", 15, "simon", "p_simon.opd", (-4, -30, 4, -1), 0, 1),
    (10, "Getsu Fuma", 16, "fuma", "p_fuma.opd", (-4, -30, 4, -1), 1, 2),
]


def character(cid):
    """A character's record as a dict (an unknown number: the first, Soma). "height": its body's rows; "centre": how far
    the point enemies aim at (its box's centre) is above its feet; "feet": its feet's y from its position."""
    try:
        cid = int(cid)
    except (TypeError, ValueError):
        cid = CHARACTERS[0][0]
    rec = next((c for c in CHARACTERS if c[0] == cid), CHARACTERS[0])
    n, name, pack, folder, opd, box, idle, walk = rec
    l, t, r, b = box
    return {"id": n, "name": name, "pack": pack, "folder": folder, "opd": opd, "box": list(box), "idle": idle,
            "walk": walk, "height": b - t + 1, "feet": b + 1, "centre": (b + 1) - (t + b) / 2.0}


def player_position(ch, floor):
    """The position (y) of a character standing on a floor whose top row is `floor` (its box's bottom row just above
    it), and the point enemies aim at (the box's centre)."""
    l, t, r, b = ch["box"]
    y = floor - 1 - b
    return y, (y + (t + b) / 2.0)


# ------------------------------------------------------------------------------------------------ the game's cells
FLOOR_SLOPES = {65, 133, 165, 129, 161, 245, 229, 213, 197, 241, 225, 209, 193, 73, 77, 137, 169, 173, 141, 201, 217,
                233, 249, 205, 221, 237, 253, 69}
CEIL_SLOPES = {67, 135, 167, 131, 163, 247, 231, 215, 199, 243, 227, 211, 195, 71}
WALL_SLOPES = {0x45, 0x47} | FLOOR_SLOPES | CEIL_SLOPES   # (hodai_game.h slope(): what the wall loop skips)
# sub_82243EA8's slope walking: the codes it follows downhill and how far a px of walking takes it down
HANDLED = {0x41: 1.0, 0x45: 1.0, 0x81: 0.5, 0xA1: 0.5, 0xA5: 0.5, 0x85: 0.5,
           0xC1: 0.25, 0xD1: 0.25, 0xE1: 0.25, 0xF1: 0.25, 0xC5: 0.25, 0xD5: 0.25, 0xE5: 0.25, 0xF5: 0.25}
UPHILL_RIGHT = {0x45, 0x85, 0xA5, 0xF5, 0xE5, 0xD5, 0xC5}   # (sub_82245890: going right these are uphill)
UPHILL_LEFT = {0x41, 0x81, 0xA1, 0xF1, 0xE1, 0xD1, 0xC1}


def is_slope(a):
    return a in WALL_SLOPES


def _half(a):
    if a & 0xC4 or not a & 0x20:
        return 0
    return 2 if a & 0x10 else 1


class Grid:
    """A room's cells (rows of codes, top first) with the exe's queries. x, y in px (y down)."""

    def __init__(self, cells):
        self.g = [list(map(int, row)) for row in cells]
        self.h = len(self.g)
        self.w = len(self.g[0]) if self.g else 0

    def cell(self, x, y):   # sub_823C31D8: outside the room 3
        cx, cy = math.floor(x / CELL), math.floor(y / CELL)
        if 0 <= cx < self.w and 0 <= cy < self.h:
            return self.g[cy][cx]
        return 3

    def solid(self, x, y):
        return self.cell(x, y) & 3 != 0

    def wall(self, x, y, right):   # sub_823C2720 (right) / sub_823C2468 (left), r6 = 0: the push out, 0 = free
        x, y = int(x), int(y)
        a = self.cell(x, y)
        if not a & 2:
            return 0
        r = (-1 - (x & 15)) if right else (16 - (x & 15))
        if a == 0xFF:
            return r
        if a & 0xC0:
            return 0
        t = _half(a)
        if (y & 15) > 8:
            return 0 if t == 1 else r
        return 0 if t == 2 else r

    def floor_q(self, x, y, flag=0):   # sub_823C2D80: negative = that far inside a floor
        x, y = int(x), int(y)
        r30 = 0
        while True:
            a = self.cell(x, y)
            if not a & 1:
                return r30
            if flag and not a & 2:
                return r30
            if a == 0xFF:
                r11 = -1 - (y & 15)
            else:
                r9 = a & 0xC0
                if r9 and not a & 2:   # a floor slope (0x823C30F0)
                    lx = (15 - (x & 15)) if a & 4 else (x & 15)
                    v = (lx >> ((a >> 6) - 1)) + ((a >> 2) & 0xC) - (y & 15) + r30 - 1
                    return v if v < 0 else 0
                t = _half(a)
                if r9 and a & 2:
                    return r30
                r11 = -1 - (y & 15)
                if t == 2:
                    return r30 if r11 > -8 else r11 + r30 + 8
                if t == 1 and r11 < -8:
                    return r30
            r30 += r11
            y += r11
            if r30 < -16:
                return r30

    def surface(self, x, y0=0):
        """The top row of the first floor at or below y0 under x (the room's bottom edge when there is none)."""
        y, y1 = int(y0), self.h * CELL
        while y < y1 and self.floor_q(int(x), y) >= 0:
            y += 1
        return y

    def game_wall_push(self, x0, y0, walls, d, r25):
        """sub_82243EA8's moving wall loop: the first non-zero push going to side d (its slope skips), before the end's
        1 px adjustment. walls: [(x, y)] as box_points makes them (x a magnitude)."""
        f4 = 0
        for wx, wy in walls:
            xq = int(x0 + (wx + 1) * d)
            yq = int(y0 + wy) + r25
            if is_slope(self.cell(xq, yq)):
                continue
            back = self.cell(xq - 16 * d, yq)
            if is_slope(back):
                f4 = 0
                continue
            if back == 3 and (is_slope(self.cell(xq - 16 * d, yq - 16)) or is_slope(self.cell(xq - 32 * d, yq))):
                f4 = 0
                continue
            f4 += self.wall(xq, yq, d > 0)
            if f4:
                return f4
        return f4


def _fdiv2(v):
    return math.floor(v / 2)


def box_points(l, t, r, b):
    """sub_82243B90's points from a box (ints, px from the position, y down): head, wall points [(|x|, y)], feet."""
    l, t, r, b = int(l), int(t), int(r), int(b)
    f1, f2 = max(_fdiv2(l - r), -25), min(_fdiv2(r - l), 25)
    feet = [(_fdiv2(l + r), b - 1), (f1, b - 1), (f2, b - 1)]
    n = min(max((abs(b - t) - 4) // 16, 0), 10)
    hw = abs(f1)
    walls = [(hw, _fdiv2(t + b))] if n == 0 else [(hw, b - 4 - 16 * i) for i in range(n + 1)]
    return (_fdiv2(l + r), t + 1), walls, feet


def end_adjust(f4):   # 0x822457D0: the push is one px short
    return f4 + 1 if f4 < 0 else f4 - 1 if f4 > 0 else 0


def push_up(g, x, y, feet):
    """r25: the first feet point's floor push at (x + fx, int(y + fy) + 1) when -16..-1, else 0."""
    fx, fy = feet[0]
    r = g.floor_q(int(x + fx), int(y + fy) + 1)
    return r if -16 <= r < 0 else 0


def on_ground(g, x, y, feet):
    """The game's grounded answer: a feet point with a floor 1 px under it."""
    return any(g.floor_q(int(x + fx), int(y + fy) + 1) < 0 for fx, fy in feet)


# The engines' probes (hodai_game.h): kWallBeyond, kFloorX, kFloorY, kBackMax, kLedgeMargin, kDrop, kNearGround
WALL_BEYOND, FLOOR_X, FLOOR_Y, BACK_MAX, LEDGE_MARGIN, DROP, NEAR_GROUND = 2, 12, 6, 10, 2, 16, 8


def _skip(g, qx, qy, d):
    if is_slope(g.cell(qx, qy)):
        return True
    b = g.cell(qx - 16 * d, qy)
    if is_slope(b):
        return True
    return b == 3 and (is_slope(g.cell(qx - 16 * d, qy - 16)) or is_slope(g.cell(qx - 32 * d, qy)))


def wall_ahead(g, x, y, d, walls, feet):
    """hodai_game.h wall_ahead with the cell query: 2 px past each wall point on side d, at its height plus r25."""
    up = push_up(g, x, y, feet)
    for wx, wy in walls:
        qx, sx, qy = int(x + d * (wx + WALL_BEYOND)), int(x + d * (wx + 1)), int(y + wy) + up
        if not _skip(g, sx, qy, d) and g.wall(qx, qy, d > 0) != 0:
            return True
    return False


def ledge_ahead(g, x, y, d, feet, standing, rising=False):
    """hodai_game.h ledge_ahead with the cell query (the floor line: the lowest feet point + 1)."""
    line = max(fy for _, fy in feet) + 1
    qx, nx, ref = int(x + d * FLOOR_X), int(x), int(y + line)
    back, stand = 0, standing
    if stand:
        back = min(max([0] + [-d * fx for fx, _ in feet]), BACK_MAX)
    elif not rising:
        r = g.floor_q(nx, ref + NEAR_GROUND)
        if -16 <= r < 0:
            stand = True
            ref += NEAR_GROUND + r + 1
    if not (stand and g.floor_q(qx, ref + FLOOR_Y) >= 0 and g.floor_q(qx, ref) >= 0):
        return False
    if g.floor_q(qx, ref + DROP - 1) < 0:
        return False
    qy = ref + int(FLOOR_X + back + FLOOR_Y + LEDGE_MARGIN)
    r = g.floor_q(qx, qy)
    if r >= 0:
        return True
    s = qy + r + 1
    drop = s - ref
    ledge = r >= -16 and drop >= DROP
    if ledge and drop <= int(FLOOR_X + back) + 1:
        if is_slope(g.cell(qx, s)) or is_slope(g.cell(qx - 16 * d, s - 1)):
            ledge = False
    return ledge


def ground_step(g, x, y, dx, vy, feet, walls):
    """sub_82243EA8's step for a body with a box, after the move put it at (x, y) (dx: the move's x this frame, vy its
    vertical speed, >= 0 falling or standing): the wall loop's push, the feet loop, the selected foot's push and the
    slope walking (gamestep.py of the parity review). -> (x, y, grounded, pushed)."""
    d = 1 if dx > 0 else -1 if dx < 0 else 0
    fx0, fy0 = feet[0]
    r = g.floor_q(int(x + fx0), int(y + fy0) + 1)
    r25 = r if -16 <= r < 0 else 0
    f6, f4 = float(r25), 0.0
    if d:
        f4 = float(g.game_wall_push(x, y, walls, d, r25))
    idx = -1
    for i, (fx, fy) in enumerate(feet):
        if g.floor_q(int(int(x + fx) + f4), int(y + fy) + 1) < 0:
            idx = i
            if i == 0:
                f6 += 1.0
            break
    grounded = idx >= 0
    if grounded and vy >= 0:
        fx, fy = feet[idx]
        xf = int(int(x + fx) + f4)
        yf = int(int(y + fy) + f6)
        r31 = g.floor_q(xf, yf)
        code = g.cell(xf, yf)
        if -16 < r31 < 0:
            f6 += r31
        if abs(dx) > 1e-5 and abs(f4) < 1e-5:
            if not code & 0xC0:
                c3 = g.cell(int(d * 16.0) + xf, int(yf + f6))
                if c3 == 3:
                    c4 = g.cell(xf, yf - 16)
                    if c4 not in (0, 3):
                        code = c4
                elif c3 == 0:
                    for k in range(1, 16):
                        c5 = g.cell(xf, yf + k)
                        if c5:
                            code = c5
                            break
                else:
                    code = c3
            if code & 0xC0:
                if code in HANDLED:
                    uphill = (d > 0 and code in UPHILL_RIGHT) or (d < 0 and code in UPHILL_LEFT)
                    if not uphill:
                        f6 += abs(dx) * HANDLED[code]
            else:
                for k in range(idx, len(feet)):
                    fxk, fyk = feet[k]
                    xk, yk = int(int(x + fxk) + f4), int(int(y + fyk) + f6)
                    if g.cell(xk, yk) & 0xC0:
                        continue
                    rk = g.floor_q(xk, yk)
                    if rk < 0:
                        if rk > -16:
                            f6 += rk
                        break
    elif not grounded or vy < 0:
        f6 = 0.0   # (in the air, or rising: no floor push)
    pushed = f4 != 0
    f4 = end_adjust(f4)
    if f6 < 0:
        f6 += 1
    return x + f4, y + f6, grounded, pushed


# ------------------------------------------------------------------------------------------------ the rooms
# (id, name) in the preview's menu order
SCENARIOS = [
    ("flat", "Same level"),
    ("above", "Enemy on a platform above"),
    ("below", "Enemy on a platform below"),
    ("slope45_up", "45° slope up to the player"),
    ("slope45_down", "45° slope down to the player"),
    ("slope2_up", "Two-cell slope up to the player"),
    ("slope2_down", "Two-cell slope down to the player"),
    ("pit", "A pit between them"),
    ("wall", "A wall between them"),
    ("ledge", "Enemy on a ledge"),
]
SCENARIO_IDS = [s for s, _ in SCENARIOS]
DIST_MIN, DIST_MAX, DIST_DEFAULT = 32, 1200, 240
# (cells) At least the game's view: 120 x 68 cells (1920 x 1080 level px; the level editor's MIN_W / MIN_H, measured
# in game: a smaller level shows in a corner and its camera jumps), as the Enemy Maker's "Test in game" arena
# (enemymaker.ARENA_W / ARENA_H); "Preview in game" builds its stage from these rooms. The floor near the bottom, so the
# players stand well below the game's HUD; MARGIN: room beside the two
MIN_COLS, ROWS = 120, 68
FLOOR_ROW, MARGIN = ROWS - 5, 12
PLATFORM_UP, PIT_W, PIT_DEEP, WALL_H, LEDGE_UP = 4, 4, 3, 4, 3


def _desc(g, col, top, codes, rises):
    """A slope going down to the right from row `top` over `rises` rows (full blocks under it); -> the column after it."""
    row = top
    for _ in range(rises):
        for code in codes:
            g[row][col] = code
            for r in range(row + 1, len(g)):
                g[r][col] = 3
            col += 1
        row += 1
    return col


def _asc(g, col, low, codes, rises):
    """A slope going up to the right from the floor at row `low` over `rises` rows; -> the column after it."""
    row = low
    for _ in range(rises):
        row -= 1
        for code in codes:
            g[row][col] = code
            for r in range(row + 1, len(g)):
                g[r][col] = 3
            col += 1
    return col


def _fill(g, c0, c1, row):
    """Full blocks from row down in columns c0..c1-1."""
    for c in range(max(c0, 0), min(c1, len(g[0]))):
        for r in range(row, len(g)):
            g[r][c] = 3


def build(scenario="flat", distance=DIST_DEFAULT, face=None):
    """A test room (see the module's docstring). distance: px from the player to the enemy (clamped to DIST_MIN..
    DIST_MAX; the features between them need room: a pit, a wall and the slopes take what they need). face: the enemy's
    start facing, -1 left / 1 right / None toward the player."""
    sid = scenario if scenario in SCENARIO_IDS else "flat"
    try:
        dist = float(distance)
    except (TypeError, ValueError):
        dist = DIST_DEFAULT
    dist = int(min(max(dist if dist == dist else DIST_DEFAULT, DIST_MIN), DIST_MAX))
    need = {"slope45_up": 112, "slope45_down": 112, "slope2_up": 128, "slope2_down": 128, "pit": PIT_W * CELL + 64,
            "wall": 64, "ledge": 96, "above": 96, "below": 96}.get(sid, DIST_MIN)
    dist = max(dist, need)
    cols = max(int(math.ceil((dist + 2 * MARGIN * CELL) / CELL)), CAMERA[0] // CELL, MIN_COLS)
    g = [[0] * cols for _ in range(ROWS)]
    xp = MARGIN * CELL + 8
    xe = xp + dist
    cp, ce, cm = xp // CELL, xe // CELL, (xp + xe) // 2 // CELL
    F = FLOOR_ROW
    if sid in ("flat", "above", "below", "wall"):
        _fill(g, 0, cols, F)
        if sid == "above":   # (a one-row platform under the enemy, kept clear of the player)
            for c in range(max(ce - 4, cp + 2), ce + 5):
                if 0 <= c < cols:
                    g[F - PLATFORM_UP][c] = 3
        elif sid == "below":
            for c in range(cp - 4, min(cp + 5, ce - 1)):
                if 0 <= c < cols:
                    g[F - PLATFORM_UP][c] = 3
        elif sid == "wall":
            for r in range(F - WALL_H, F):
                g[r][cm] = 3
    elif sid in ("slope45_up", "slope2_up"):   # (the player's side higher: down to the right)
        codes, rises = ([0x41], 3) if sid == "slope45_up" else ([0x81, 0xA1], 2)
        s = cm - len(codes) * rises // 2
        _fill(g, 0, s, F - rises)
        end = _desc(g, s, F - rises, codes, rises)
        _fill(g, end, cols, F)
    elif sid in ("slope45_down", "slope2_down"):   # (the player's side lower: up to the right)
        codes, rises = ([0x45], 3) if sid == "slope45_down" else ([0xA5, 0x85], 2)
        s = cm - len(codes) * rises // 2
        _fill(g, 0, s, F)
        end = _asc(g, s, F, codes, rises)
        _fill(g, end, cols, F - rises)
    elif sid == "pit":
        s = cm - PIT_W // 2   # (its floor PIT_DEEP cells down: a ledge to a walker, a jump gets out)
        _fill(g, 0, s, F)
        _fill(g, s, s + PIT_W, F + PIT_DEEP)
        _fill(g, s + PIT_W, cols, F)
    elif sid == "ledge":   # (the enemy's side raised; its edge 3 cells toward the player)
        edge = max(ce - 3, cp + 2)
        _fill(g, 0, edge, F)
        _fill(g, edge, cols, F - LEDGE_UP)
    grid = Grid(g)
    return {"id": sid, "name": dict(SCENARIOS)[sid], "cell": CELL, "cols": cols, "rows": ROWS, "cells": g,
            "player": {"x": xp, "floor": grid.surface(xp)}, "enemy": {"x": xe, "floor": grid.surface(xe)},
            "camera": {"w": CAMERA[0], "h": CAMERA[1]}, "distance": dist,
            "face": face if face in (-1, 1) else (-1 if xp < xe else 1)}


def grid_of(room):
    return Grid(room["cells"])
