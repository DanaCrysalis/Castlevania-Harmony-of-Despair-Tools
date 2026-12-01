// Poison Worm (CotM enemy 50) inside its own enemy module, DLL_PWorm (M1 of docs/research/CATACOMBS_PORT.md 2.3): the
// 8-bit DLC Bat (DLL_FCbat) cloned to slot 0x87600000 by hodlib/moduleclone.py; this file replaces the Bat's
// hang-and-swoop with CotM's Poison Worm. From Dana's poison_worm_module.cpp (CVHDmods catacombs, his DLL_Cm050 at
// 0x89380000: every module address here is his - 0x01D80000), with the port's changes (2.6):
//   - the enemy-spawn route for small worms is gone (spawn 8224C478, refused above 200 live enemies; Dana's `shots =
//     0`), and with it its thread_local g_spawning_child, the child row and the children's own frame: small worms are
//     always the shots of dllshotPWorm;
//   - poison_worm_tuning.txt is gone: Dana's final values are the constants below (Q12);
//   - the [pworm] diagnostic lines are off (COTM_LOG), the sprite dumps gone;
//   - the state is a heap object made at first use; the exe guard (cotm_common.h ExeOk) falls back to the Bat's code.
//
// Module object (0x44EC bytes), from the Bat's code:
//   +0x9C/+0xA0  player position (float x, y)    +0xA4/+0xA8  own position
//   +0xAC/+0xB0  velocity in px/s (applied by the exe)
//   +0x2B8       sprite object                    +0x1C8 shot request list
//   +0x44C0      Bat state (0 hang, 1 fly, ... 4 dying); +0x44D1/+0x44D2/+0x44D3 hit flags
// Export 1 (0x876113F0) is the factory, slot 1 (0x876117E0) the Bat's shared empty function, slot 2 (0x876115A0) the
// spawn setup, slot 7 (0x876117E8) the per-frame update (f1 = frame time). The exe reaches all of them through the
// vtable / export, so overriding them needs no rewrite.
//
// The mass hangs (animation 0), creeps toward the player's x within home_range of where it spawned, re-aiming every
// 2-4 s, never flies. While the player is below it (|dx| <= 96, 0 < dy <= 156, CotM's numbers) it releases small
// worms as enemy shots: bursts of 4, 20-40 frames apart, then 210 frames, with at most 12 of its shots within their
// lifetime. A hit throws worm chunks; its death sinks in place with explosions and chunks, then the Bat's own death.
#include COTM_MODULE_HEADER
#include "cotm_common.h"
#include <algorithm>
#include <random>
#include <unordered_map>
#include <unordered_set>
#include <vector>

REX_EXTERN(__imp__sub_876113F0);
REX_EXTERN(__imp__sub_876117E0);
REX_EXTERN(__imp__sub_876115A0);
REX_EXTERN(__imp__sub_876117E8);

namespace pworm {
namespace {
using namespace cotm;

constexpr uint32_t kBase = 0x87600000;   // the module's slot (moduleclone.MODULES["DLL_PWorm"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "DLL_PWorm's code names its own addresses for its slot");
#endif
constexpr uint32_t kAllocPtr = kBase + 0x314A4;   // module global: game allocator (r3 = size)
constexpr uint32_t kFreePtr = kBase + 0x314A8;    // module global: game free (r3 = pointer)
constexpr uint32_t kPoisonTouch = 0x4000;          // attack attribute: poison (player side)
constexpr float kFrame = 60.0f;                    // CotM per-frame values -> per second
constexpr uint32_t kShotId = 0x4050;               // dllshotPWorm
constexpr uint32_t kShotAttributes = 0x40000042 | kPoisonTouch;   // Legion's body request + poison

// Dana's final tuning (his Tuning defaults; no tuning file shipped)
constexpr float kCreepSpeed = 7.5f;       // CotM 0.125 px/frame
constexpr float kHomeRange = 32.0f;       // CotM: +-32 px of its spawn x
constexpr float kRetargetMin = 2.0f, kRetargetMax = 4.0f;   // CotM: 120-239 frames
constexpr float kRangeX = 96.0f, kRangeY = 156.0f;          // CotM release range
constexpr float kDropY = 24.0f;           // CotM: released 24-28 px below the parent
constexpr float kDropSpreadX = 10.0f;
constexpr float kBurstGapMin = 20.0f / kFrame, kBurstGapMax = 40.0f / kFrame;
constexpr float kBurstPause = 210.0f / kFrame;
constexpr int kBurst = 4;
constexpr int kMaxChildren = 12;
constexpr float kShotLife = 20.0f;        // s; dllshotPWorm's kLife (counts toward kMaxChildren)
constexpr int kHitDebris = 3;             // worm chunks thrown per hit (CotM: debris for 3 frames after a hit)
constexpr int kDeathDebrisFirst = 0;      // extra chunks the moment it dies (CotM: none)
constexpr float kDeathDebrisGap = 6.0f / kFrame;   // CotM: every 6 ticks while dying
constexpr float kDeathTime = 60.0f / kFrame;       // CotM: final puff after 60 ticks
constexpr float kExplosionY = 18.0f;      // px below the hang point (flames cover the mass)
constexpr float kDeathSink = 0.0f;        // px/s; CotM explodes in place (user, 2026-11-20)

struct Worm {
  bool started = false;
  float home_x = 0, home_y = 0;
  float retarget = 0, dir = 0;    // creep
  float release = 0;              // seconds to the next release check
  int left_in_burst = kBurst;
  bool dying = false;             // CotM death sink running
  float death_t = 0, debris_t = 0, explode_t = 0;
  float clock = 0;                // seconds alive
  std::vector<float> shot_expiry; // when each released small-worm shot runs out
};

struct State {
  std::unordered_map<uint32_t, Worm> worms;
  std::unordered_set<uint32_t> unloaded;   // made by the factory, shot preload not queued yet
  std::mt19937 rng{0x50574D31};
};
Lock g_lock;
State* g_state = nullptr;
State& S() { return Lazy(g_state); }   // (under g_lock)

float Uniform(float lo, float hi) { return std::uniform_real_distribution<float>(lo, hi)(S().rng); }

// Fire one shot, filled as Legion fills its body request. Request +0x18 (the shot's +0x21C): 0 right / 1 left for a
// small worm; 2 left / 3 right marks a worm-chunk debris, 4 an explosion (dllshotPWorm makes both harmless).
enum class Shot { kWorm, kChunk, kExplosion };
bool ReleaseShot(const PPCContext& caller, uint8_t* base, uint32_t o, float x, float y, float dir,
                 Shot kind = Shot::kWorm) {
  const uint32_t r = NewRequest(caller, base, o, kAllocPtr, kFreePtr);
  if (!r) return false;
  RequestDefaults(base, r, kEnemyShot, kShotId, 0x40000042);
  const uint32_t marker = kind == Shot::kExplosion ? 4 : kind == Shot::kChunk ? (dir < 0 ? 2 : 3) : (dir < 0 ? 1 : 0);
  FillShot(base, r, o, x, y, marker, 0.6f, kind != Shot::kWorm ? kHarmless : kShotAttributes);
  return true;
}

// One worm chunk from the mass's body (its sprite hangs 0-16 px below the position).
void ThrowDebris(const PPCContext& caller, uint8_t* base, uint32_t o) {
  const float x = Float(base, o + 0xA4) + Uniform(-12.0f, 12.0f);
  const float y = Float(base, o + 0xA8) + Uniform(2.0f, 12.0f);
  const float dir = Uniform(0.0f, 1.0f) < 0.5f ? -1.0f : 1.0f;
  const bool queued = ReleaseShot(caller, base, o, x, y, dir, Shot::kChunk);
  COTM_LOG("[pworm] {:08X} debris at {:.0f},{:.0f}: {}", o, x, y, queued ? "queued" : "NOT queued");
  (void)queued;
}

// CotM's death explosion (effect spawner 0x08014848 kind 1, random spread 14 x 8 px), its origin 18 px below the hang
// point so the flames cover the mass's body (Dana, from the user's CotM captures).
void Explode(const PPCContext& caller, uint8_t* base, uint32_t o) {
  const float x = Float(base, o + 0xA4) + Uniform(-10.0f, 10.0f);
  const float y = Float(base, o + 0xA8) + kExplosionY + Uniform(-4.0f, 4.0f);
  ReleaseShot(caller, base, o, x, y, 1.0f, Shot::kExplosion);
}

void Frame(const PPCContext& ctx, uint8_t* base, uint32_t o, Worm& w, float dt) {
  const float x = Float(base, o + 0xA4), y = Float(base, o + 0xA8);
  if (!w.started) {
    w.started = true;
    w.home_x = x; w.home_y = y;
    w.retarget = 0;
    w.release = 0;
    w.left_in_burst = kBurst;
    COTM_LOG("[pworm] {:08X} hangs at {:.0f},{:.0f}", o, x, y);
  }
  const float px = Float(base, o + 0x9C), py = Float(base, o + 0xA0);
  w.retarget -= dt;
  if (w.retarget <= 0) {
    w.dir = px > x ? 1.0f : -1.0f;
    w.retarget = Uniform(kRetargetMin, kRetargetMax);
  }
  if (x < w.home_x - kHomeRange) w.dir = 1.0f;
  if (x > w.home_x + kHomeRange) w.dir = -1.0f;
  Float(base, o + 0xAC, w.dir * kCreepSpeed);
  Float(base, o + 0xB0, 0.0f);

  w.clock += dt;
  std::erase_if(w.shot_expiry, [&](float t) { return t <= w.clock; });
  w.release -= dt;
  if (w.release <= 0) {
    const float dx = std::fabs(px - x), dy = py - y;
    if (dy > 0 && dx <= kRangeX && dy <= kRangeY) {     // CotM: player below and near
      // the cap counts this mass's shots still within their lifetime
      if (int(w.shot_expiry.size()) < kMaxChildren) {
        const float cx = x + Uniform(-kDropSpreadX, kDropSpreadX);
        const float cy = y + kDropY + Uniform(0.0f, 4.0f);
        const float dir = Uniform(0.0f, 1.0f) < 0.5f ? -1.0f : 1.0f;   // CotM: random crawl direction
        const bool queued = ReleaseShot(ctx, base, o, cx, cy, dir);
        if (queued) w.shot_expiry.push_back(w.clock + kShotLife);
        COTM_LOG("[pworm] {:08X} small worm at {:.0f},{:.0f}: {}", o, cx, cy, queued ? "queued" : "NOT queued");
      }
      if (--w.left_in_burst <= 0) {
        w.left_in_burst = kBurst;
        w.release = kBurstPause;
      } else {
        w.release = Uniform(kBurstGapMin, kBurstGapMax);
      }
    } else {
      w.release = Uniform(kBurstGapMin, kBurstGapMax);
    }
  }
}
}  // namespace
}  // namespace pworm

// Factory (export 1): remember the objects it makes (slot 1 queues their shot preload).
REX_EXTERN(sub_876113F0) {
  using namespace pworm;
  __imp__sub_876113F0(ctx, base);
  if (!ExeOk(base, "pworm")) return;
  if (ctx.r3.u32) {
    Hold h(g_lock);
    S().unloaded.insert(ctx.r3.u32);
  }
}

// Slot 1 (the 8-bit Bat's is an empty blr): queue the preload request for the small-worm shot, as Legion's slot 1
// (0x8BF11A18) queues its shots; the game reads the list when it builds the enemy (82250F78 -> 8248A690) and clears
// it. The function is shared by the Bat's vtable slots 1, 5, 6, 8, 9, 25, 81, 83, other vtables and the module's
// startup table (r3 = 0 there: Dana's first build crashed loading Chapter 1, 2026-11-20), so only the first call on an
// object the factory just made queues the preload; the game makes that call (vtable +4) right after the factory.
REX_EXTERN(sub_876117E0) {
  using namespace pworm;
  const uint32_t o = ctx.r3.u32;
  __imp__sub_876117E0(ctx, base);
  {
    Hold h(g_lock);
    if (!g_state || !S().unloaded.erase(o)) return;
  }
  const uint32_t r = NewRequest(ctx, base, o, kAllocPtr, kFreePtr);
  if (r) RequestDefaults(base, r, kEnemyShot, kShotId, 0x40000042);
  COTM_LOG("[pworm] {:08X} preload: shot (11, 0x{:X}) {}", o, kShotId, r ? "queued" : "NOT queued");
}

// Spawn setup (slot 2): poison on contact, natively. The body flags at +0x1DC (set through vtable +0x220, 0x40000029
// after the Bat's setup) are the attack attributes the player's damage routine 8244BF10 receives in r7, which maps
// 0x4000 -> poison (Dana, tested 2026-11-20). CotM: the mass and the small worms poison.
REX_EXTERN(sub_876115A0) {
  using namespace pworm;
  const uint32_t o = ctx.r3.u32;
  __imp__sub_876115A0(ctx, base);
  if (!ExeOk(base, "pworm")) return;
  Put(base, o + 0x1DC, Read(base, o + 0x1DC) | kPoisonTouch);
  Hold h(g_lock);
  S().worms.erase(o);   // (a reused object starts again)
}

// Per-frame update (slot 7).
REX_EXTERN(sub_876117E8) {
  using namespace pworm;
  if (!ExeOk(base, "pworm")) { __imp__sub_876117E8(ctx, base); return; }
  const uint32_t o = ctx.r3.u32;
  const float dt = FrameTime(ctx);
  // A hit that doesn't kill (the game's slot-31 callback sets +0x44D2) would switch the Bat to state 1 and fly it
  // with the small worm's falling frames ("just a single worm flying away weirdly", user 2026-11-20). The mass stays a
  // mass: the hit is absorbed here, so it keeps hanging and releasing, and dies from its own frame.
  const bool hanging = !base[o + 0x44D1] && Read(base, o + 0x44C0) == 0;
  Hold h(g_lock);
  auto& st = S();
  auto it = st.worms.find(o);
  const bool started = it != st.worms.end() && it->second.started;
  if (base[o + 0x44D2] && !base[o + 0x44D3] && hanging) {
    base[o + 0x44D2] = 0;
    if (started)                                        // CotM: a hit throws worm-chunk debris
      for (int k = 0; k < kHitDebris; ++k) ThrowDebris(ctx, base, o);
  }
  // CotM death (0x080582EC): stop, debris and explosions every 6 ticks for 60 ticks; then the Bat's own death (hide,
  // the game's death effect) is the final puff. Collision goes off at once (+0x229, as the Bat's death does).
  if (base[o + 0x44D3] && hanging && started) {
    Worm& w = it->second;
    if (!w.dying) {
      w.dying = true;
      w.death_t = 0;
      w.debris_t = kDeathDebrisGap - 2.0f / kFrame;    // CotM: tick % 6 == 2
      w.explode_t = kDeathDebrisGap - 1.0f / kFrame;   // CotM: tick % 6 == 1
      base[o + 0x229] = 0;
      for (int k = 0; k < kDeathDebrisFirst; ++k) ThrowDebris(ctx, base, o);
    }
    w.death_t += dt;
    w.debris_t += dt;
    w.explode_t += dt;
    if (w.explode_t >= kDeathDebrisGap) {
      w.explode_t -= kDeathDebrisGap;
      Explode(ctx, base, o);
    }
    if (w.debris_t >= kDeathDebrisGap) {
      w.debris_t -= kDeathDebrisGap;
      ThrowDebris(ctx, base, o);
    }
    const bool done = w.death_t >= kDeathTime;
    Float(base, o + 0xAC, 0.0f);
    Float(base, o + 0xB0, done ? 0.0f : kDeathSink);
    if (!done) {
      BatSpriteSync(base, o);
      return;                                          // the Bat's death waits until the sink ends
    }
  }
  const bool normal = !base[o + 0x44D1] && !base[o + 0x44D2] && !base[o + 0x44D3] && Read(base, o + 0x44C0) == 0;
  if (!normal) {                                       // hit, dying, ...: the Bat's own code
    st.worms.erase(o);
    __imp__sub_876117E8(ctx, base);
    return;
  }
  Frame(ctx, base, o, st.worms[o], dt);
  BatSpriteSync(base, o);                              // as the Bat's update ends
}
