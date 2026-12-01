// Soma's Skeleton Bomber soul (soul 118; M10 of docs/research/CATACOMBS_PORT.md 2.3): the module dllshotSoulSBomb (the
// R. Zombie soul's code, cloned to slot 0x87F00000 by hodlib/moduleclone.py). From Dana's
// skeleton_bomber_soul_module.cpp (his dllshotSoulCm007 at 0x85A00000: every module address here is his +
// 0x02500000), with the port's changes only: the state is a heap object made at first use, the log lines are off,
// and the exe guard (cotm_common.h ExeOk) falls back to the R. Zombie soul's code. Design (user, 2026-11-22): throws a
// bomb. Untested upstream (one fix of Dana's).
//
// The cast shot is the bomb: lobbed from Soma's hand (16 px ahead, 40 up) at 3 px/tick forward and 2.5 up, with the
// CotM bomb's gravity (0x16C1 / 65536 px/tick^2), animation 0. It explodes on the first enemy or the first floor, wall
// or ceiling. An enemy touch shows in the shot's wrapper (a hit-record object): its contact callback 82484918 stores
// what it struck at +0xB8 / +0xBC, so a change there while flying is a hit (Dana 2026-11-22: the template's slot 16 is
// not called on hits). Then: the CotM explosion, animation 1, 48 ticks, whose frames carry the growing boxes, then the
// template ends the shot (its timer +0x320 pushed past its limit +0x32C). Uses the Lightning Orb's helpers
// (cotm_orb_spell.h): wrapper lookup, terrain calls, drawing.
#include COTM_MODULE_HEADER
#include "cotm_orb_spell.h"

REX_EXTERN(__imp__sub_87F11D38);
REX_EXTERN(__imp__sub_87F12038);

namespace sbomb_soul {
namespace {
using namespace cotm_orb;

constexpr uint32_t kBase = 0x87F00000;   // the module's slot (moduleclone.MODULES["dllshotSoulSBomb"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotSoulSBomb's code names its own addresses for its slot");
#endif
constexpr uint32_t kAnimBomb = 0, kAnimBlast = 1, kAnimBlank = 2;
constexpr float kForward = 3.0f, kUp = 2.5f, kGravity = float(0x16C1) / 65536.0f;
constexpr int kBlastTicks = 48, kFlightTicks = 360, kForget = 600;

struct Bomb {
  uint32_t handle = 0;
  bool blast = false, ended = false, hit = false;
  int t = 0, end_t = 0;
  float x = 0, y = 0, vx = 0, vy = 0, dir = 1;
  uint32_t struck[2] = {0, 0};                       // the wrapper's +0xB8 / +0xBC at the cast
};

struct BombState {
  std::unordered_map<uint32_t, Bomb> bombs;
  std::unordered_map<uint32_t, int> waiting;
};
Lock g_bomb_lock;
BombState* g_bomb_state = nullptr;
BombState& B() { return Lazy(g_bomb_state); }   // (under g_bomb_lock)
}  // namespace
}  // namespace sbomb_soul

// Per-frame update (vtable slot 9; the template's 0x84211D38).
REX_EXTERN(sub_87F11D38) {
  using namespace sbomb_soul;
  if (!cotm::ExeOk(base, "bomb-soul")) { __imp__sub_87F11D38(ctx, base); return; }
  const uint32_t o = ctx.r3.u32;
  const uint32_t handle = WrapperHandle(base, o);
  {
    std::unordered_map<uint32_t, int>* waiting;
    {
      Hold h(g_bomb_lock);
      waiting = &B().waiting;
    }
    if (Unlinked(ctx, base, "bomb-soul", handle, [](PPCContext& c, uint8_t* b) { __imp__sub_87F11D38(c, b); },
                 *waiting, g_bomb_lock, kAnimBlank))
      return;
  }
  Bomb b;
  bool fresh = false;
  {
    Hold h(g_bomb_lock);
    auto& bombs = B().bombs;
    auto it = bombs.find(o);
    if (it != bombs.end() && it->second.handle == handle) b = it->second;
    else {
      b.handle = handle;
      const float dir = Float(base, o + 0x324);
      b.dir = (dir == 1.0f || dir == -1.0f) ? dir : 1.0f;
      b.x = Float(base, o + 0x5C) + b.dir * 16.0f;
      b.y = Float(base, o + 0x60) - 40.0f;
      b.vx = b.dir * kForward;
      b.vy = -kUp;
      if (const uint32_t w = Wrapper(base, o)) { b.struck[0] = Read(base, w + 0xB8); b.struck[1] = Read(base, w + 0xBC); }
      fresh = true;
    }
  }
  if (fresh) {
    Float(base, o + 0x5C, b.x);
    Float(base, o + 0x60, b.y);
  }
  if (b.ended) {                                         // the template ends and destroys it
    Float(base, o + 0x64, 0.0f);
    Float(base, o + 0x68, 0.0f);
    Float(base, o + 0x320, Float(base, o + 0x32C) + 1.0f);
    __imp__sub_87F11D38(ctx, base);
    Draw(base, o, kAnimBlank, false);
    Hold h(g_bomb_lock);
    if (++b.end_t > kForget) B().bombs.erase(o); else B().bombs[o] = b;
    return;
  }
  const float dt = FrameTime(ctx);
  ++b.t;
  if (!b.blast) {
    if (const uint32_t w = Wrapper(base, o)) {
      const uint32_t s0 = Read(base, w + 0xB8), s1 = Read(base, w + 0xBC);
      if (s0 != b.struck[0] || s1 != b.struck[1]) b.hit = true;
    }
    b.x += b.vx; b.y += b.vy; b.vy += kGravity;
    const float ahead = b.vx >= 0 ? 4.0f : -4.0f;
    if (b.hit || AnyTerrain(ctx, base, b.x, b.y + 4.0f) || AnyTerrain(ctx, base, b.x + ahead, b.y) ||
        AnyTerrain(ctx, base, b.x, b.y - 4.0f)) {
      b.blast = true; b.t = 0;
    } else if (b.t >= kFlightTicks) {
      b.ended = true;
    }
  } else if (b.t >= kBlastTicks) {
    b.ended = true;
  }
  if (b.ended) Draw(base, o, kAnimBlank, false);
  else {
    MoveTo(base, o, b.x, b.y, dt);
    if (b.blast) { Float(base, o + 0x64, 0.0f); Float(base, o + 0x68, 0.0f); }
    Draw(base, o, b.blast ? kAnimBlast : kAnimBomb, b.dir > 0);   // the art faces left
  }
  Hold h(g_bomb_lock);
  B().bombs[o] = b;
}

// Slot 16 (the template's "end now", called when the shot hits): a flying bomb explodes instead; an exploding one
// keeps exploding. Anything else ends as the template does.
REX_EXTERN(sub_87F12038) {
  using namespace sbomb_soul;
  const uint32_t o = ctx.r3.u32;
  if (cotm::ExeOk(base, "bomb-soul")) {
    Hold h(g_bomb_lock);
    auto& bombs = B().bombs;
    auto it = bombs.find(o);
    if (it != bombs.end() && !it->second.ended) {
      if (!it->second.blast) it->second.hit = true;
      return;
    }
  }
  __imp__sub_87F12038(ctx, base);
}
