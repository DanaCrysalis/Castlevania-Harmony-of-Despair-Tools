// Cerberus's lightning orb as a player spell: Soma's Cerberus soul (dllshotSoulCerbs, soul 117) and Charlotte's
// Lightning Orb (dllshotLearnCerbs, learningset 26); also the helpers the Skeleton Bomber soul uses. From Dana's
// cerberus_orb_spell.h (CVHDmods catacombs), with the port's changes only: no dynamic initialisation (the state is a
// heap object made at first use, one recursive lock for what were two mutexes), the exe guard (cotm_common.h ExeOk,
// in the module sources), and the log lines off by default.
//
// Design (user, 2026-11-21): cast, the orb floats quickly up to a set height (stopping lower under a ceiling) and rains
// piercing lightning bolts down, as Cerberus's attack does (cerbs_module.cpp TickOrb / TickBolts).
//
// The cast shot becomes the orb. Every bolt piece is another shot of the same module from the skill factory 82487EF8
// (as Soma's own cast 824501D0: kind, ID, owner handle, &x/y, facing, 0, level, 0), owned by the caster (shot +0xA4,
// the owner handle the shot init 82481D60 stores), so each piece hits as the caster's attack. While the orb or a piece
// is alive this code drives it and the template's update never runs (so a hit never ends it: the bolts pierce); at
// the end its lifetime is pushed past its limit and the template's update ends and destroys it (R. Zombie soul: +0x320
// timer, +0x32C limit, +0x318 state).
//
// Two objects make a shot: the exe's wrapper (0x1CC bytes, 8248DB90: +0x04 handle, +0xA4 owner handle, +0x118
// learnable item, +0x180 the module object) and the module object this code runs on (r3 of its vtable; +0x298 = the
// wrapper's handle, set through slot 305). Module object fields (all shot modules share the base class): +0x5C/+0x60
// position, +0x64/+0x68 velocity px/s (the exe moves the shot), +0x204 level, +0x258 sprite request (+0x00 animation,
// +0x1C apply, +0x10 speed, +0x29 shown, +0x30 mirrored, +0x38/+0x3C scale, +0x50 rotation), +0x268/+0x26C extra
// layers, +0x324 direction (+-1.0, R. Zombie soul).
#pragma once
#include <algorithm>
#include <random>
#include <unordered_map>
#include "cotm_common.h"

namespace cotm_orb {
using namespace cotm;

constexpr float kPi = 3.14159265f;

// Cerberus's shot sprite (cotm_cerberus_art SHOT_ANIM)
enum Anim : uint32_t { kSmall = 0, kSmallFade = 6, kFlare = 13, kBolt = 16, kBlank = 25 };

// Tuning (ticks at 60 per second, px): Dana's final values
constexpr float kHandForward = 16.0f, kHandUp = 40.0f;   // the cast starts at the hand, not the feet
constexpr float kRiseSpeed = 6.0f;                       // "floats quickly up"
constexpr float kRiseHeight = 112.0f;                    // the set height above the hand
constexpr float kCeilingGap = 12.0f;                     // stops this far under a ceiling
constexpr int kSwellTicks = 5;
constexpr int kRainBase = 90, kRainPerLevel = 10;        // raining time: 1.5 s + 1/6 s per level
constexpr int kBoltEvery = 12;                           // a column every 12 ticks (CotM's orb)
constexpr float kDrift = 0.6f;                           // sway: px per tick, turning every 40 ticks
constexpr int kDriftTurn = 40;
constexpr int kFadeTicks = 24;
constexpr float kPieceStep = 32.0f;                      // bolt pieces 32 px apart (CotM 0x17E)
constexpr int kPieceTicks = 12, kMaxPieces = 12;         // a piece shows 4 frames x 3 ticks; columns to 384 px
constexpr int kForgetTicks = 600;                        // ended shots are forgotten after this
constexpr int kLinkWait = 60;                            // frames a shot may run without its wrapper link

struct Shot {
  uint32_t handle = 0;
  bool bolt = false, ended = false;
  uint32_t row = 0;                    // an enemy's shot: Cerberus's puppet row (see EnemyRow)
  int phase = 0, t = 0, end_t = 0, wave = 0, bolt_n = 0, rain = kRainBase, gen = 0, level = 0;
  float x = 0, y = 0, risen = 0, base_y = 0, vx = kDrift, dir = 1;
  int order[4] = {0, 1, 2, 3};
};

struct State {
  std::unordered_map<uint32_t, Shot> shots;       // object -> state (handle checked: objects are reused)
  bool pending = false;                           // a piece being made by the factory right now
  Shot pending_shot;
  std::unordered_map<uint32_t, int> unlinked;     // frames a shot has run without its wrapper link
  std::unordered_map<uint32_t, uint32_t> wrappers;   // module object -> wrapper handle
  std::mt19937 rng{0xCE5BE105u};
  int logged = 0;
};
inline Lock g_lock;
inline State* g_state = nullptr;
inline State& S() { return Lazy(g_state); }   // (under g_lock)

inline uint32_t ObjectOf(uint8_t* base, uint32_t handle) {
  const uint32_t manager = Read(base, kHandleTable);
  if (!manager || !handle) return 0;
  const uint32_t table = Read(base, manager + 0xAC);
  if (!table) return 0;
  const uint32_t entry = table + ((handle << 4) & 0xFFFF0u);
  return Read(base, entry) == handle ? Read(base, entry + 4) : 0;
}

// The module object's +0x298 (slot 305) is not kept by the R. Zombie soul class (Dana 2026-11-21: always FFFFFFFF in
// its update), so the wrapper is found once by scanning the handle table for the entry whose object's +0x180 is this
// module object, and remembered.
inline uint32_t FindWrapperHandle(uint8_t* base, uint32_t o) {
  const uint32_t manager = Read(base, kHandleTable);
  if (!manager) return 0;
  const uint32_t table = Read(base, manager + 0xAC), end = Read(base, manager + 0xB0);
  if (!table || end <= table || end - table > 65536u * 16) return 0;
  for (uint32_t e = table; e + 16 <= end; e += 16) {
    const uint32_t h = Read(base, e), obj = Read(base, e + 4);
    if (h && h != 0xFFFFFFFF && obj >= 0x40000000 && obj < 0xA0000000 && Read(base, obj + 0x180) == o) return h;
  }
  return 0;
}
inline uint32_t WrapperHandle(uint8_t* base, uint32_t o) {
  Hold h(g_lock);
  auto& wrappers = S().wrappers;
  auto it = wrappers.find(o);
  if (it != wrappers.end()) {
    const uint32_t w = ObjectOf(base, it->second);
    if (w && Read(base, w + 0x180) == o) return it->second;
    wrappers.erase(it);                                  // reused object: look again
  }
  const uint32_t found = FindWrapperHandle(base, o);
  if (found) wrappers[o] = found;
  return found;
}
inline uint32_t Wrapper(uint8_t* base, uint32_t o) { return ObjectOf(base, WrapperHandle(base, o)); }
inline uint32_t Owner(uint8_t* base, uint32_t o) {
  const uint32_t w = Wrapper(base, o);
  return w ? Read(base, w + 0xA4) : 0;
}

inline void Draw(uint8_t* base, uint32_t o, uint32_t anim, bool mirrored) {
  if (const uint32_t s = Read(base, o + 0x258)) {
    base[s + 0x29] = 1;
    Float(base, s + 0x50, 0.0f);
    Float(base, s + 0x38, 1.0f);
    Float(base, s + 0x3C, 1.0f);
    if (Read(base, s + 0x00) != anim) {
      Put(base, s + 0x00, anim);
      base[s + 0x1C] = 1;
      Float(base, s + 0x10, 1.0f);
    }
    Put(base, s + 0x30, mirrored ? 2 : 0);
  }
  const uint32_t b = Read(base, o + 0x268), e = Read(base, o + 0x26C);
  if (b && e > b && e - b <= 8 * 0x84)
    for (uint32_t l = b; l < e; l += 0x84) base[l + 0x29] = 0;
}

// Move to (x, y) this frame by velocity, as the puppets do (the exe applies it).
inline void MoveTo(uint8_t* base, uint32_t o, float x, float y, float dt) {
  Float(base, o + 0x64, (x - Float(base, o + 0x5C)) / dt);
  Float(base, o + 0x68, (y - Float(base, o + 0x60)) / dt);
}

struct Module { uint32_t kind, id; const char* tag; };

// Cerberus fires his orbs and bolts as Lightning Orb shots (cerbs_module.cpp Spawn), so Charlotte's guard can learn
// them, as 8-bit Fishmen fire R. Fireball's own module. Such a shot is owned by an enemy (wrapper +0x08 bit 0x10, set
// by 82481D60 from the owner; a player's shots get 0x08) and carries the boss's table | row in the request's +0x18,
// which 8248DB90 stores at wrapper +0x170. Rows: 32 bytes, x, y, animation (0xFFFFFFFF: remove), flags (bit 0
// mirrored), as cotm_puppet_shot.h reads them.
inline uint32_t EnemyRow(uint8_t* base, uint32_t o) {
  const uint32_t w = Wrapper(base, o);
  if (!w) return 0;
  const uint32_t flags = Read(base, w + 0x08), marker = Read(base, w + 0x170);
  if (!(flags & 0x10) || (flags & 0x08) || marker < 0x10000 || marker >= 0xA0000000) return 0;
  return (marker & ~0xFFu) + (marker & 0xFF) * 32;
}

// One bolt piece from the skill factory, owned by the caster.
inline void SpawnPiece(PPCContext& ctx, uint8_t* base, const Module& m, uint32_t o, const Shot& from, float x, float y,
                       int gen) {
  const uint32_t owner = Owner(base, o);
  if (!owner || gen >= kMaxPieces || Solid(ctx, base, kFloorPush, x, y)) return;   // the column ends at a floor
  Shot piece;
  piece.bolt = true; piece.x = x; piece.y = y; piece.gen = gen; piece.level = from.level;
  {
    Hold h(g_lock);
    std::shuffle(std::begin(piece.order), std::end(piece.order), S().rng);
    S().pending = true;
    S().pending_shot = piece;
  }
  PPCContext call = ctx;
  call.r1.u32 = (ctx.r1.u32 - 0x400) & ~15u;
  Put(base, call.r1.u32, ctx.r1.u32);
  const uint32_t pos = call.r1.u32 + 0x200;                 // inside this frame, above the callee's
  Float(base, pos, x);
  Float(base, pos + 4, y);
  call.r3.u64 = m.kind; call.r4.u64 = m.id; call.r5.u64 = owner;
  call.r6.u64 = pos; call.r7.u64 = 1; call.r8.u64 = 0; call.r9.u64 = uint32_t(from.level); call.r10.u64 = 0;
  rex::runtime::ResolveIndirectFunction(kSkillFactory)(call, base);   // (unlocked: its setup runs Update)
  const uint32_t handle = call.r3.u32;
  const uint32_t wrapper = ObjectOf(base, handle);
  const uint32_t obj = wrapper ? Read(base, wrapper + 0x180) : 0;     // the module object
  Hold h(g_lock);
  auto& s = S();
  s.pending = false;
  if (obj) {
    auto it = s.shots.find(obj);
    if (it == s.shots.end() || it->second.handle != handle) { piece.handle = handle; s.shots[obj] = piece; }
  }
  COTM_LOG("[{}] bolt piece {} at ({:.0f}, {:.0f}): handle {:08X} object {:08X}", m.tag, gen, x, y, handle, obj);
}

// The template's update ends the shot: its timer past its limit, nothing drawn.
inline void End(Shot& s) { s.ended = true; s.end_t = 0; }

// A shot that has no wrapper link yet: the setup (slot 4) runs the update once before the wrapper holds this module
// object, so the shot cannot be told apart yet (Dana 2026-11-21: Cerberus's orb, read then, was taken for a cast). It
// waits for the next frame; never linked, the template ends it. True when the caller should return.
template <typename Native>
bool Unlinked(PPCContext& ctx, uint8_t* base, const char* tag, uint32_t handle, Native native,
              std::unordered_map<uint32_t, int>& waiting, Lock& lock, uint32_t blank) {
  const uint32_t o = ctx.r3.u32;
  if (handle != 0 && handle != 0xFFFFFFFF) {
    Hold h(lock);
    waiting.erase(o);
    return false;
  }
  Float(base, o + 0x64, 0.0f);
  Float(base, o + 0x68, 0.0f);
  int waited;
  {
    Hold h(lock);
    waited = ++waiting[o];
  }
  if (waited > kLinkWait) {
    if (waited == kLinkWait + 1) COTM_NOTE("[{}] shot {:08X} never got its wrapper; ending it", tag, o);
    Float(base, o + 0x320, Float(base, o + 0x32C) + 1.0f);
    native(ctx, base);
    Draw(base, o, blank, false);
  }
  return true;
}

// Per-frame update (vtable slot 9). native = the template's own update.
template <typename Native>
void Update(PPCContext& ctx, uint8_t* base, const Module& m, Native native) {
  const uint32_t o = ctx.r3.u32;
  const uint32_t handle = WrapperHandle(base, o);
  {
    std::unordered_map<uint32_t, int>* waiting;
    {
      Hold h(g_lock);
      waiting = &S().unlinked;
    }
    if (Unlinked(ctx, base, m.tag, handle, native, *waiting, g_lock, kBlank)) return;
  }
  const float dt = FrameTime(ctx);
  Shot s;
  bool fresh = false;
  {
    Hold h(g_lock);
    auto& st = S();
    auto it = st.shots.find(o);
    if (it != st.shots.end() && it->second.handle == handle) s = it->second;
    else if (st.pending) { s = st.pending_shot; s.handle = handle; fresh = true; }
    else if (const uint32_t row = EnemyRow(base, o)) {   // Cerberus's orb or bolt
      s.handle = handle;
      s.row = row;
      s.x = Float(base, o + 0x5C);
      s.y = Float(base, o + 0x60);
    } else {                                             // a cast: the orb
      s.handle = handle;
      const float dir = Float(base, o + 0x324);
      s.dir = (dir == 1.0f || dir == -1.0f) ? dir : 1.0f;
      s.level = std::min<int>(base[o + 0x204], 9);
      s.rain = kRainBase + kRainPerLevel * s.level;
      s.x = Float(base, o + 0x5C) + s.dir * kHandForward;
      s.y = Float(base, o + 0x60) - kHandUp;
      s.vx = kDrift * s.dir;
      fresh = true;
      COTM_LOG("[{}] cast {:08X} (handle {:08X}, level {}) at ({:.0f}, {:.0f})", m.tag, o, handle, s.level, s.x, s.y);
    }
  }
  if (fresh) {
    Float(base, o + 0x5C, s.x);
    Float(base, o + 0x60, s.y);
  }
  if (s.ended) {
    Float(base, o + 0x64, 0.0f);
    Float(base, o + 0x68, 0.0f);
    Float(base, o + 0x320, Float(base, o + 0x32C) + 1.0f);
    native(ctx, base);
    Draw(base, o, kBlank, false);
    Hold h(g_lock);
    if (++s.end_t > kForgetTicks) S().shots.erase(o); else S().shots[o] = s;
    return;
  }
  ++s.t;
  uint32_t anim = kSmall;
  bool mirrored = false;
  if (s.row) {                                           // follow the boss's row
    anim = Read(base, s.row + 8);
    mirrored = Read(base, s.row + 12) & 1;
    if (anim == 0xFFFFFFFF) End(s);
    else { s.x = Float(base, s.row + 0); s.y = Float(base, s.row + 4); }
  } else if (s.bolt) {
    anim = kBolt + uint32_t(s.order[std::min(s.t / 3, 3)]);
    mirrored = (s.t / 3) & 1;
    if (s.t == 3) SpawnPiece(ctx, base, m, o, s, s.x, s.y + kPieceStep, s.gen + 1);
    if (s.t >= kPieceTicks) End(s);
  } else {
    switch (s.phase) {
      case 0: {                                          // rise to the set height, or under a ceiling
        anim = kSmall;
        const float step = std::min(kRiseSpeed, kRiseHeight - s.risen);
        if (Solid(ctx, base, kCeilingPush, s.x, s.y - step - kCeilingGap) || step <= 0) { s.phase = 1; s.t = 0; break; }
        s.y -= step; s.risen += step;
        if (s.risen >= kRiseHeight) { s.phase = 1; s.t = 0; }
        break;
      }
      case 1:                                            // swell into the orb
        anim = kSmall + uint32_t(std::min(s.t, 3));
        if (s.t >= kSwellTicks) { s.phase = 2; s.t = 0; s.base_y = s.y; }
        break;
      case 2:                                            // sway and rain bolts
        s.wave += 0x217;
        s.y = s.base_y - 6.0f * std::sin(float(s.wave) / 65536.0f * 2 * kPi);
        if (s.t % kDriftTurn == 0) s.vx = -s.vx;
        s.x += s.vx;
        anim = s.t < 8 ? kSmall + uint32_t(3 + std::min(s.t / 3, 2)) : kFlare;
        if (s.t >= 8 && (s.t - 8) % kBoltEvery == 0) {
          const float side = (++s.bolt_n & 1) ? 1.0f : -1.0f;
          int spread;
          {
            Hold h(g_lock);
            spread = std::uniform_int_distribution<int>(0, 4)(S().rng);
          }
          SpawnPiece(ctx, base, m, o, s, s.x + side * float(spread), s.y + kPieceStep, 0);
        }
        if (s.t >= s.rain) { s.phase = 3; s.t = 0; }
        break;
      case 3:                                            // shrink away
        anim = kSmallFade + uint32_t(std::max(0, 5 - s.t / 4));
        if (s.t >= kFadeTicks) End(s);
        break;
    }
  }
  if (s.ended) Draw(base, o, kBlank, false);
  else {
    MoveTo(base, o, s.x, s.y, dt);
    Draw(base, o, anim, mirrored);
  }
  Hold h(g_lock);
  S().shots[o] = s;
}
}  // namespace cotm_orb
