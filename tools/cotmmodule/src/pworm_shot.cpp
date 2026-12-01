// Small Poison Worm as an enemy shot (M2 of docs/research/CATACOMBS_PORT.md 2.3): code inside its own shot module,
// dllshotPWorm = Legion's falling body (dllshotRegionHuman, category 11 ID 0x65) cloned to slot 0x87700000 with shot
// ID 0x4050, poison added and the worm's sprite (hodlib/moduleclone.py). The mass (DLL_PWorm) fires it through its
// shot request list (+0x1C8). From Dana's poison_worm_shot_module.cpp (his dllshotCm050w at 0x85780000: every module
// address here is his + 0x01F80000), with the port's changes only: the state is a heap object made at first use, its
// log lines are gone, and the exe guard (cotm_common.h ExeOk) falls back to the falling body's own code.
//
// Legion's body, from its code (slot addresses at this slot):
//   slot 4 (0x87711AB8) setup: +0x324 state 0, +0x330 facing (1 = left, from the request's +0x18), +0x328 speed factor
//     1.0, +0x32C speed = facing * 30 px/s, +0x64 = +0x32C, sprites +0x258 (body) and +0x268 (death); sprite +0x30 = 2
//     when moving right, else 0.
//   slot 8: lifetime +0x31C += dt; past 300 s (state < 2) -> state 2.
//   slot 9 (0x87711D40) update, f1 = frame time: state 0 airborne (vy += 588 px/s^2 up to 300 px/s; the terrain
//     callback lands it: state 1); 1 on the floor: vx = +0x32C * +0x328; floor push +0x234 == 0 -> falls again
//     (state 0); 2 start dying (death sprite), 3 dying spray, 4 destroy.
// The worm keeps all of that and changes: crawl speed (CotM 9.375 px/s), turning at walls (wall contacts +0x23C left /
// +0x240 right, as the R. Zombie soul's walk uses them), and a lifetime of kLife seconds (the mass counts its shots for
// that long toward its 12). Markers 2 / 3 (a chunk thrown left / right) and 4 (an explosion) are the mass's debris.
#include COTM_MODULE_HEADER
#include "cotm_common.h"
#include <random>
#include <unordered_map>

REX_EXTERN(__imp__sub_87711AB8);
REX_EXTERN(__imp__sub_87711D40);

namespace pworm_shot {
namespace {
using namespace cotm;

constexpr uint32_t kBase = 0x87700000;   // the module's slot (moduleclone.MODULES["dllshotPWorm"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotPWorm's code names its own addresses for its slot");
#endif
constexpr float kCrawl = 9.375f;     // px/s (CotM 0.15625 px/frame)
constexpr float kLife = 20.0f;       // s; the mass's kShotLife
constexpr uint32_t kFallAnim = 0x70;  // cotm_enemy_art SHOT_FALL_ANIM: the small worm's falling frames
constexpr uint32_t kCrawlAnim = 0x72; // crawl (every other slot of the shot sprite crawls too)
constexpr uint32_t kDeathAnim = 0x71; // SHOT_DEATH_ANIM: debris flicker

// Worm-chunk debris (the mass's hits and death, CotM actor 0x08058D60): a chunk flies up and out under gravity, shows a
// debris animation (frames 12-19, which carry no hitboxes in this sprite) and becomes an explosion when it ends.
constexpr uint32_t kDebrisAnims[] = {0x60, 0x61, 0x62, 0x63};   // SHOT_DEBRIS_ANIMS
constexpr float kDebrisGravity = 420.0f;
// CotM's explosion (SHOT_EXPLOSION_ANIM): 4+4+6+6+6+6 ticks, played once.
constexpr uint32_t kExplosionAnim = 0x64;
constexpr float kExplosionTime = 32.0f / 60.0f;
struct Debris { float vx, vy, age, life; uint32_t anim; bool exploding; };

struct State {
  std::unordered_map<uint32_t, Debris> debris;
  std::mt19937 rng{0x50574D32};
};
Lock g_lock;
State* g_state = nullptr;
State& S() { return Lazy(g_state); }   // (under g_lock)
float Uniform(float lo, float hi) { return std::uniform_real_distribution<float>(lo, hi)(S().rng); }

// The body sprite +0x258 is what shows at the shot's position; it is hidden at setup (+0x29 = 0) until the body lands.
// Vtable +0x2D0 does not change an animation: it appends a sprite layer (0x84 bytes) to the list at +0x264 (+0x268
// begin, +0x26C end) drawn at Legion's body offset. Legion changes an animation by writing the sprite's +0x00 and
// setting +0x1C. So the worm draws only on +0x258 and hides the layers.
void SetAnim(uint8_t* base, uint32_t sprite, uint32_t anim) {
  if (Read(base, sprite + 0x00) == anim) return;
  Put(base, sprite + 0x00, anim);
  base[sprite + 0x1C] = 1;
}

void Draw(uint8_t* base, uint32_t o, uint32_t anim) {
  if (const uint32_t s = Read(base, o + 0x258)) {
    base[s + 0x29] = 1;
    SetAnim(base, s, anim);
  }
  const uint32_t b = Read(base, o + 0x268), e = Read(base, o + 0x26C);
  if (b && e > b && e - b <= 8 * 0x84)
    for (uint32_t l = b; l < e; l += 0x84) base[l + 0x29] = 0;
}

void Face(uint8_t* base, uint32_t o, bool left) {
  base[o + 0x330] = left ? 1 : 0;
  if (const uint32_t s = Read(base, o + 0x258)) Put(base, s + 0x30, left ? 0 : 2);
}
}  // namespace
}  // namespace pworm_shot

// Setup (slot 4): a chunk or an explosion gets its own flight; a small worm the worm's crawl speed.
REX_EXTERN(sub_87711AB8) {
  using namespace pworm_shot;
  const uint32_t o = ctx.r3.u32;
  __imp__sub_87711AB8(ctx, base);
  if (!ExeOk(base, "pworm-shot")) return;
  const uint32_t marker = Read(base, o + 0x21C);
  if (marker == 2 || marker == 3 || marker == 4) {
    const bool chunk_left = marker == 2;
    Debris d;
    {
      Hold h(g_lock);
      if (marker == 4)
        d = Debris{0.0f, 0.0f, 0.0f, kExplosionTime, kExplosionAnim, true};
      else
        d = Debris{(chunk_left ? -1.0f : 1.0f) * Uniform(30.0f, 90.0f), -Uniform(90.0f, 180.0f), 0.0f,
                   Uniform(0.35f, 0.6f), kDebrisAnims[S().rng() % 4], false};
      S().debris[o] = d;
    }
    Face(base, o, chunk_left);
    Draw(base, o, d.anim);
    Float(base, o + 0x64, d.vx);
    Float(base, o + 0x68, d.vy);
    return;
  }
  {
    Hold h(g_lock);
    S().debris.erase(o);   // (a reused object is a worm now)
  }
  const bool left = base[o + 0x330] != 0;
  Float(base, o + 0x32C, left ? -kCrawl : kCrawl);
  Float(base, o + 0x64, Float(base, o + 0x32C) * Float(base, o + 0x328));
  Draw(base, o, kFallAnim);
}

// Per-frame update (slot 9): lifetime and wall turns around the body's own update.
REX_EXTERN(sub_87711D40) {
  using namespace pworm_shot;
  if (!ExeOk(base, "pworm-shot")) { __imp__sub_87711D40(ctx, base); return; }
  const uint32_t o = ctx.r3.u32;
  {
    std::unique_lock<Lock> lock(g_lock);
    auto& debris = S().debris;
    auto it = debris.find(o);
    if (it != debris.end()) {                          // a chunk: its own flight, not the body's states
      const float dt = FrameTime(ctx);
      Debris& d = it->second;
      d.age += dt;
      if (!d.exploding) d.vy += kDebrisGravity * dt;
      if (!d.exploding && d.age >= d.life)             // the fake worm bursts
        d = Debris{0.0f, 0.0f, 0.0f, kExplosionTime, kExplosionAnim, true};
      Float(base, o + 0x64, d.vx);
      Float(base, o + 0x68, d.vy);
      Draw(base, o, d.anim);
      if (d.age < d.life) return;
      debris.erase(it);
      lock.unlock();
      Put(base, o + 0x324, 4);                         // the body's update destroys it (vtable +0x158)
      __imp__sub_87711D40(ctx, base);
      return;
    }
  }
  const int32_t state = int32_t(Read(base, o + 0x324));
  if (state < 2 && Float(base, o + 0x31C) > kLife) Put(base, o + 0x324, 2);   // crawls off: dies with its spray
  __imp__sub_87711D40(ctx, base);
  const uint32_t now = Read(base, o + 0x324);
  Draw(base, o, now == 0 ? kFallAnim : now == 1 ? kCrawlAnim : kDeathAnim);
  if (now == 1) {                                                               // on the floor
    const bool left = base[o + 0x330] != 0;
    if (Read(base, o + (left ? 0x23C : 0x240)) != 0) {
      Face(base, o, !left);
      Float(base, o + 0x32C, -Float(base, o + 0x32C));
    }
    Float(base, o + 0x64, Float(base, o + 0x32C) * Float(base, o + 0x328));
  }
}
