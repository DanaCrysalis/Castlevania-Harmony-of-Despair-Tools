// Skeleton Bomber (CotM enemy 7) inside its own enemy module, DLL_SBomb (M8 of docs/research/CATACOMBS_PORT.md 2.3):
// the 8-bit DLC Bat (DLL_FCbat) cloned to slot 0x87D00000 by hodlib/moduleclone.py, as the Poison Worm's is at
// 0x87600000. Behaviour from the user's own ROM (Dana's SKELETON_BOMBER_SPEC.md, code 0x0802BEF4-0x0802CC08). From
// Dana's skeleton_bomber_module.cpp (his DLL_Cm007 at 0x89400000: every module address here is his - 0x01700000),
// with the port's changes only: the state is a heap object made at first use (the puppet table and its rows in each
// bomber's own entry), the log lines are off, and the exe guard (cotm_common.h ExeOk) falls back to the Bat's code.
// Untested upstream (Dana's build 2).
//
// Module object (the Bat's): +0x9C/+0xA0 player position, +0xA4/+0xA8 own position, +0xAC/+0xB0 velocity px/s (the
// exe applies it), +0x2B8 sprite request (+0x30 facing: 2 = mirrored to face right; the art faces left), +0x44C0 Bat
// state, +0x44D2 hit, +0x44D3 dying, +0x1C8 shot request list. With the 8-bit Skeleton's terrain settings
// (GiveGravity) the exe keeps it on the floor and reports contacts: +0x258 floor, +0x260 / +0x264 walls. Its position
// is its feet, exactly on the floor (memory read in game: y 1184 = the floor). Dana's kFeet = 8 ("Bat-based walkers
// rest 8 px above the floor") threw the bomb from, and measured the throw ranges from, 8 px below them: dropped.
//
// CotM (60 ticks per second):
//   walk  0.25 px/tick (animation 0). A turn timer (40 at spawn) counts down; at 0 it turns and restarts at 30-40
//         ticks (it was heading toward the player while within 48 px, or away while farther) or 10-15 (otherwise). A
//         wall turns it, timer 30-40.
//   throw a throw timer (0 at spawn): at 0 it restarts at 150-210 ticks, and with the player within 136 px across and
//         112 px up/down the bomber stops and throws (animation 1: 15 + 6 + 15 ticks); else the timer is quartered. The
//         bomb leaves at the third frame, 14 px ahead and 24 px up from the feet: across = (facing the player)
//         min(dx, 160) / 136 px/tick, else 0-1/16; up = 2 px/tick, plus 3 (min(dx, 160) + min(dy, 120)) / 496 when the
//         player is above. Then it walks on in a random direction. (User, 2026-11-21: it turns to face the player first.)
//   bomb  gravity 0x16C1 / 65536 px/tick^2 (animation 0 of the shot sprite); it explodes when it touches a floor, wall
//         or ceiling (animation 1, 48 ticks, CotM's growing boxes, fire); off for good after 6 s in the air.
//   death animation 2 (32 ticks: the bones scatter), then the Bat's own death (the game's death effect).
#include COTM_MODULE_HEADER
#include "cotm_common.h"
#include <algorithm>
#include <random>
#include <unordered_map>
#include <unordered_set>
#include <vector>

REX_EXTERN(__imp__sub_87D113F0);
REX_EXTERN(__imp__sub_87D117E0);
REX_EXTERN(__imp__sub_87D115A0);
REX_EXTERN(__imp__sub_87D117E8);

namespace sbomb {
namespace {
using namespace cotm;

constexpr uint32_t kBase = 0x87D00000;   // the module's slot (moduleclone.MODULES["DLL_SBomb"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "DLL_SBomb's code names its own addresses for its slot");
#endif
constexpr uint32_t kAllocPtr = kBase + 0x314A4, kFreePtr = kBase + 0x314A8;   // module globals the game sets
constexpr float kTick = 1.0f / 60.0f;
constexpr uint32_t kShotId = 0x4007;               // dllshotSBomb
constexpr uint32_t kRemove = 0xFFFFFFFF;
constexpr int kRows = 32;
constexpr uint32_t kFire = 0x4000010A;             // attack attributes: fire (as the 8-bit Fishman's fireball)

// Body animations (cotm_bomber_art BODY_ANIM) and the shot's (SHOT_ANIM)
enum : uint16_t { kAnimWalk = 0, kAnimThrow = 1, kAnimDeath = 2 };
enum : uint32_t { kShotBomb = 0, kShotBlast = 1 };

// CotM numbers (per tick)
constexpr float kWalk = 0.25f;
constexpr int kThrowTicks = 15 + 6 + 15, kRelease = 15 + 6, kDeathTicks = 32, kBlastTicks = 48, kBombLife = 360;
constexpr float kGravity = float(0x16C1) / 65536.0f;

struct Bomb { int row; float x, y, vx, vy; int t; bool blast; };

struct Bomber {
  bool started = false, throwing = false, dying = false;
  int dir = -1, turn_t = 40, throw_t = 0, t = 0, stun = 0, death_t = 0;
  float acc = 0;
  uint16_t anim = 0xFFFF;
  std::vector<Bomb> bombs;
  uint32_t table = 0;                 // its puppet table (guest)
  std::vector<bool> used;
};

struct State {
  std::unordered_map<uint32_t, Bomber> bombers;
  std::unordered_set<uint32_t> unloaded;   // made by the factory, preload not queued yet
  std::mt19937 rng{0x5B0B3E7u};
};
Lock g_lock;
State* g_state = nullptr;
State& S() { return Lazy(g_state); }   // (under g_lock)

int Random(int n) { return std::uniform_int_distribution<int>(0, n - 1)(S().rng); }

// ---- the puppet table (as Cerberus's) ------------------------------------------------------------------------------
uint32_t Row(uint32_t table, int row) { return table + 32 * row; }

void SetRow(uint8_t* base, uint32_t table, int row, float x, float y, uint32_t anim, bool mirrored) {
  if (!table || row < 0) return;
  const uint32_t r = Row(table, row);
  Float(base, r + 0, x);
  Float(base, r + 4, y);
  Put(base, r + 8, anim);
  Put(base, r + 12, mirrored ? 1 : 0);
  Float(base, r + 16, 0.0f);
  Float(base, r + 20, 1.0f);
  Float(base, r + 24, 1.0f);
}

// A new puppet shot on a free row; returns the row (-1 if none).
int Spawn(const PPCContext& ctx, uint8_t* base, uint32_t o, Bomber& b, float x, float y, uint32_t anim) {
  if (!b.table) {
    const uint32_t alloc = Read(base, kAllocPtr);
    if (!alloc) return -1;
    const uint32_t raw = CallGuest(ctx, base, alloc, kRows * 32 + 0x100);
    if (!raw) return -1;
    b.table = (raw + 0xFF) & ~0xFFu;                   // row number in the low byte of the marker
    for (int k = 0; k < kRows; ++k) { std::memset(base + Row(b.table, k), 0, 32); Put(base, Row(b.table, k) + 8, kRemove); }
    b.used.assign(kRows, false);
  }
  int row = -1;
  for (int k = 0; k < kRows; ++k) if (!b.used[k]) { row = k; break; }
  if (row < 0) return -1;
  const uint32_t r = NewRequest(ctx, base, o, kAllocPtr, kFreePtr);
  if (!r) return -1;
  b.used[row] = true;
  SetRow(base, b.table, row, x, y, anim, false);
  RequestDefaults(base, r, kEnemyShot, kShotId);
  FillShot(base, r, o, x, y, b.table | uint32_t(row), 1.0f, kFire);
  return row;
}

void Remove(uint8_t* base, Bomber& b, int row) {
  if (!b.table || row < 0) return;
  Put(base, Row(b.table, row) + 8, kRemove);
  b.used[row] = false;                                 // the shot reads the removal next frame
}

// ---- the bomber ---------------------------------------------------------------------------
void SetAnimation(uint8_t* base, uint32_t o, Bomber& b, uint16_t anim) {
  if (b.anim == anim) return;
  const uint32_t sprite = Read(base, o + 0x2B8);
  if (!sprite) return;
  b.anim = anim;
  SpriteRequest(base, sprite, anim);
}

void SetFacing(uint8_t* base, uint32_t o, int dir) {
  if (const uint32_t sprite = Read(base, o + 0x2B8)) Put(base, sprite + 0x30, dir > 0 ? 2 : 0);
}

void Throw(const PPCContext& ctx, uint8_t* base, uint32_t o, Bomber& b) {
  const float x = Float(base, o + 0xA4), feet = Float(base, o + 0xA8);
  const float px = Float(base, o + 0x9C), py = Float(base, o + 0xA0);
  const float dx = std::min(std::fabs(px - x), 160.0f), dy = std::min(std::fabs(py - feet), 120.0f);
  const bool facing_player = (px - x) * float(b.dir) > 0;
  Bomb bomb{-1, x + 14.0f * float(b.dir), feet - 24.0f, 0, 0, 0, false};
  bomb.vx = float(b.dir) * (facing_player ? dx / 136.0f : float(Random(0x1001)) / 65536.0f);
  bomb.vy = -2.0f - (py < feet ? 3.0f * (dx + dy) / 496.0f : 0.0f);
  bomb.row = Spawn(ctx, base, o, b, bomb.x, bomb.y, kShotBomb);
  if (bomb.row >= 0) b.bombs.push_back(bomb);
  COTM_LOG("[bomber] {:08X} throws at {:.0f},{:.0f} (player at {:.0f},{:.0f}): {}", o, bomb.x, bomb.y, px, py,
           bomb.row >= 0 ? "queued" : "NOT queued");
}

void TickBombs(const PPCContext& ctx, uint8_t* base, Bomber& b) {
  for (Bomb& m : b.bombs) {
    ++m.t;
    if (m.blast) {
      if (m.t >= kBlastTicks) { Remove(base, b, m.row); m.row = -1; }
      continue;
    }
    m.x += m.vx; m.y += m.vy; m.vy += kGravity;
    const bool hit = AnyTerrain(ctx, base, m.x, m.y + 3) || AnyTerrain(ctx, base, m.x + (m.vx >= 0 ? 3.0f : -3.0f), m.y) ||
                     AnyTerrain(ctx, base, m.x, m.y - 3);
    if (hit) {                                         // CotM: explode (sound 0x18A)
      m.blast = true; m.t = 0;
      SetRow(base, b.table, m.row, m.x, m.y, kShotBlast, false);
      continue;
    }
    if (m.t >= kBombLife) { Remove(base, b, m.row); m.row = -1; continue; }
    SetRow(base, b.table, m.row, m.x, m.y, kShotBomb, m.vx < 0);
  }
  std::erase_if(b.bombs, [](const Bomb& m) { return m.row < 0; });
}

void Tick(const PPCContext& ctx, uint8_t* base, uint32_t o, Bomber& b) {
  ++b.t;
  TickBombs(ctx, base, b);
  const float x = Float(base, o + 0xA4), feet = Float(base, o + 0xA8);
  const float px = Float(base, o + 0x9C), py = Float(base, o + 0xA0);
  if (b.stun > 0) { --b.stun; Float(base, o + 0xAC, 0.0f); return; }
  if (b.throwing) {                                    // 0x0802C40C / 0x0802C4C4
    Float(base, o + 0xAC, 0.0f);
    SetAnimation(base, o, b, kAnimThrow);
    if (++b.death_t == kRelease) Throw(ctx, base, o, b);   // death_t doubles as the throw clock
    if (b.death_t >= kThrowTicks) {
      b.throwing = false; b.death_t = 0;
      b.dir = Random(2) ? 1 : -1;                      // CotM: walks on either way
      SetAnimation(base, o, b, kAnimWalk);
    }
    SetFacing(base, o, b.dir);
    return;
  }
  // walk (0x0802C2B4)
  SetAnimation(base, o, b, kAnimWalk);
  if (--b.throw_t <= 0) {
    b.throw_t = Random(61) + 150;
    if (std::fabs(px - x) <= 136.0f && std::fabs(py - feet) <= 112.0f) {
      b.throwing = true; b.death_t = 0;
      b.dir = px >= x ? 1 : -1;                        // user (2026-11-21): always throw toward the player
      COTM_LOG("[bomber] {:08X} sees the player: throw", o);
      SetFacing(base, o, b.dir);
      Float(base, o + 0xAC, 0.0f);
      return;
    }
    b.throw_t /= 4;
  }
  const bool wall = (b.dir < 0 && Read(base, o + 0x260)) || (b.dir > 0 && Read(base, o + 0x264));
  if (wall) { b.dir = -b.dir; b.turn_t = Random(11) + 30; }
  if (--b.turn_t <= 0) {
    const bool is_far = std::fabs(px - x) > 48.0f;
    const bool toward = (px - x) * float(b.dir) > 0;
    b.turn_t = (toward ? !is_far : is_far) ? Random(11) + 30 : Random(6) + 10;   // 0x0802C396
    b.dir = -b.dir;
  }
  Float(base, o + 0xAC, float(b.dir) * kWalk * 60.0f);
  SetFacing(base, o, b.dir);
}
}  // namespace
}  // namespace sbomb

// Factory (export 1): remember new objects; slot 1 queues their shot preload.
REX_EXTERN(sub_87D113F0) {
  using namespace sbomb;
  __imp__sub_87D113F0(ctx, base);
  if (!ExeOk(base, "bomber")) return;
  if (ctx.r3.u32) {
    Hold h(g_lock);
    S().unloaded.insert(ctx.r3.u32);
  }
}

// Slot 1 (the Bat's shared empty function; only the first call after the factory counts: pworm_module.cpp).
REX_EXTERN(sub_87D117E0) {
  using namespace sbomb;
  const uint32_t o = ctx.r3.u32;
  __imp__sub_87D117E0(ctx, base);
  {
    Hold h(g_lock);
    if (!g_state || !S().unloaded.erase(o)) return;
  }
  const uint32_t r = NewRequest(ctx, base, o, kAllocPtr, kFreePtr);
  if (r) RequestDefaults(base, r, kEnemyShot, kShotId);
  COTM_LOG("[bomber] {:08X} preload: shot (11, 0x{:X}) {}", o, kShotId, r ? "queued" : "NOT queued");
}

// Spawn setup (slot 2): a floor walker.
REX_EXTERN(sub_87D115A0) {
  using namespace sbomb;
  const uint32_t o = ctx.r3.u32;
  __imp__sub_87D115A0(ctx, base);
  if (!ExeOk(base, "bomber")) return;
  GiveGravity(base, o, 8.0f);
  Hold h(g_lock);
  S().bombers[o] = Bomber{};
}

// Per-frame update (slot 7).
REX_EXTERN(sub_87D117E8) {
  using namespace sbomb;
  if (!ExeOk(base, "bomber")) { __imp__sub_87D117E8(ctx, base); return; }
  const uint32_t o = ctx.r3.u32;
  const float dt = FrameTime(ctx);
  const bool dying = base[o + 0x44D3] != 0;
  std::unique_lock<Lock> lock(g_lock);
  auto& bombers = S().bombers;
  if (dying && !bombers.count(o)) {                    // its CotM death has run (as the worm's `started`): the Bat's
    // own death code from here on, not a second 32-tick death
    lock.unlock();
    __imp__sub_87D117E8(ctx, base);
    return;
  }
  auto& b = bombers[o];
  if (base[o + 0x44D2] && !dying) {                   // a hit: CotM's short stun, not the Bat's flight
    base[o + 0x44D2] = 0;
    b.stun = 12;
  }
  if (dying) {                                         // CotM death: the bones scatter, then the Bat's death
    if (!b.dying) {
      b.dying = true; b.death_t = 0;
      base[o + 0x229] = 0;
      Float(base, o + 0xAC, 0.0f);
      Float(base, o + 0xB0, 0.0f);
      SetAnimation(base, o, b, kAnimDeath);
    }
    b.acc += dt;
    while (b.acc >= kTick) { b.acc -= kTick; ++b.death_t; TickBombs(ctx, base, b); }
    if (b.death_t < kDeathTicks) {
      BatSpriteSync(base, o);
      return;
    }
    // bombs in the air and explosions still on screen go with it (the shot ends on a removed row; nothing else would
    // end it once the state is gone)
    for (Bomb& m : b.bombs) Remove(base, b, m.row);
    bombers.erase(o);
    lock.unlock();
    __imp__sub_87D117E8(ctx, base);
    return;
  }
  if (Read(base, o + 0x44C0) != 0) {                   // any other Bat state: its own code
    lock.unlock();
    __imp__sub_87D117E8(ctx, base);
    return;
  }
  if (!b.started) {
    b.started = true;
    b.dir = Float(base, o + 0x9C) >= Float(base, o + 0xA4) ? 1 : -1;
  }
  b.acc = std::min(b.acc + dt, 4 * kTick);
  while (b.acc >= kTick) { b.acc -= kTick; Tick(ctx, base, o, b); }
  // the exe keeps it on the floor (gravity from the 8-bit Skeleton's settings)
  if (!Read(base, o + 0x258)) Float(base, o + 0xB0, std::min(Float(base, o + 0xB0) + 600.0f * dt, 300.0f));
  else Float(base, o + 0xB0, 0.0f);
  BatSpriteSync(base, o);                              // as the Bat's update ends
}
