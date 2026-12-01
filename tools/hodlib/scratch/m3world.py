"""M3 offline world: an AI-run from-scratch enemy's real XEX, driven as the exe drives it, in a room under the game's
own rules (m2world.World), now with a player: the exe pushes the nearest player's target point each frame (s125, the
"no target" (0, 0) when there is none), as it does for every DLC enemy.

  World(xex, room, x, y, face, player=(px, py) or None).run(frames) -> [Frame]   (Frame.ai: the AI's fields)
"""
import struct

from . import ailib, m2world


class World(m2world.World):
    def __init__(self, xex, room, x, y, face=-1, seed=7, k=1.0, player=None, hp=30.0):
        self.player = player
        self.hp = hp
        super().__init__(xex, room, x, y, face=face, seed=seed, k=k)

    def _push(self):
        super()._push()
        m = self.m
        px, py = self.player if self.player else (0.0, 0.0)
        m.call(125, *self._f2(px, py))

    def f64(self, off):
        return struct.unpack(">d", self.m.mem.read(self.m.obj + off, 8))[0]

    def ai(self):
        u = self.m.u32
        s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v   # noqa: E731
        return {"state": u(ailib.AI_STATE), "pc": u(ailib.AI_PC), "move": s32(u(ailib.AI_MOVE)),
                "grav": s32(u(ailib.AI_GRAV)), "walls": s32(u(ailib.AI_WALLS)), "box": u(ailib.AI_BOX),
                "dir": s32(u(ailib.F_DIR)), "say": u(ailib.AI_SAY), "sayn": u(ailib.AI_SAYN),
                "time": self.f64(ailib.AI_TIME), "atk": self.f64(ailib.AI_ATK),
                "descr": self.m.u8(ailib.DESCR_OFF), "gravity553": self.m.u8(553),
                "collide": self.points is not None, "home": (self.f64(ailib.AI_HOMEX), self.f64(ailib.AI_HOMEY))}

    def frame(self, dt=m2world.DT):
        fr = super().frame(dt)
        out = AFrame()
        for k in m2world.Frame.__slots__:
            setattr(out, k, getattr(fr, k))
        out.ai = self.ai()
        return out


class AFrame:
    """m2world's Frame plus .ai (the AI's fields)."""

    def __repr__(self):
        return "f%d x=%.1f y=%.1f vx=%.1f vy=%.1f %s" % (self.n, self.x, self.y, self.vx, self.vy, self.ai)
