// Poison Worm soul (soul 116; M3 of docs/research/CATACOMBS_PORT.md 2.3): code inside the soul's own shot module,
// dllshotSoulPWorm (the 8-bit DLC's R. Zombie soul, dllshotSoulFCzombi, cloned to slot 0x87800000 by
// hodlib/moduleclone.py). From Dana's poison_worm_soul_module.cpp (his dllshotSoulCm050 at 0x85700000: every module
// address here is his + 0x02100000), unchanged but for the exe guard (cotm_common.h ExeOk).
//
// The R. Zombie soul's update (vtable slot 9, 0x87811D38; f1 = frame time) already does the terrain natively:
//   +0x318 state: 0 start, 1 airborne (vy += 640 px/s^2 until the exe-written floor push +0x234 says it is on a floor,
//          then it snaps onto it), 2 walk (vx = dir * 60 px/s, turns at the wall contacts +0x23C / +0x240, falls again
//          when the floor ends), 3-5 end and destroy.
//   +0x5C/+0x60 position, +0x64/+0x68 velocity (px/s), +0x324 direction (+-1).
// The worm only changes the motion: thrown up and forward on the first frame (state 0) instead of dropping, and a
// worm's crawl instead of a zombie's walk.
#include COTM_MODULE_HEADER
#include "cotm_common.h"

REX_EXTERN(__imp__sub_87811D38);

namespace pworm_soul {
namespace {
using namespace cotm;

constexpr uint32_t kBase = 0x87800000;   // the module's slot (moduleclone.MODULES["dllshotSoulPWorm"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotSoulPWorm's code names its own addresses for its slot");
#endif
constexpr float kThrowSpeedX = 90.0f;    // px/s forward
constexpr float kThrowSpeedY = 210.0f;   // px/s up (the module adds 640 px/s^2 gravity)
constexpr float kCrawlSpeed = 24.0f;     // px/s on the floor (R. Zombie walks at 60)
constexpr float kHandForward = 20.0f;    // the throw starts at Soma's hand, not his feet (user, 2026-11-20):
constexpr float kHandUp = 40.0f;         // px in front of / above the shot's spawn point, which is at his feet
// Lifetime: the template sets +0x32C = 3 + 0.25 * soul level (+0x204) seconds at cast (slot 4); +0x320 counts up by
// frame time and the worm fades once it passes the limit. User (2026-11-20): stay out a decent amount longer.
constexpr float kLifeBase = 8.0f;
constexpr float kLifePerLevel = 0.5f;
}  // namespace
}  // namespace pworm_soul

// Per-frame update (vtable slot 9).
REX_EXTERN(sub_87811D38) {
  using namespace pworm_soul;
  if (!ExeOk(base, "pworm-soul")) { __imp__sub_87811D38(ctx, base); return; }
  const uint32_t o = ctx.r3.u32;
  const uint32_t state = Read(base, o + 0x318);
  float dir = Float(base, o + 0x324);
  if (!(dir == 1.0f || dir == -1.0f)) dir = 1.0f;
  if (state == 0) {                                  // thrown from the hand, not dropped at the feet
    Float(base, o + 0x5C, Float(base, o + 0x5C) + dir * kHandForward);
    Float(base, o + 0x60, Float(base, o + 0x60) - kHandUp);
    Float(base, o + 0x64, dir * kThrowSpeedX);
    Float(base, o + 0x68, -kThrowSpeedY);
    const float level = static_cast<float>(base[o + 0x204]);
    Float(base, o + 0x32C, kLifeBase + kLifePerLevel * level);
  }
  __imp__sub_87811D38(ctx, base);
  if (Read(base, o + 0x318) == 2) Float(base, o + 0x64, Float(base, o + 0x324) * kCrawlSpeed);
}
