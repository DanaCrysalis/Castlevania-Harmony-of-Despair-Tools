// Puppet shots: Cerberus's beam pieces and the Skeleton Bomber's bombs (dllshotCerbs, dllshotSBomb: Legion's falling
// body, dllshotRegionHuman, cloned by hodlib/moduleclone.py). From Dana's cerberus_shot_module.cpp and
// skeleton_bomber_shot_module.cpp (the same code twice), unchanged in what they do.
//
// The enemy runs CotM's projectile logic and fires a request whose +0x18 (this object's +0x21C) is the address of a row
// in its puppet table | the row number. Each row is 32 bytes, big-endian: float x, float y, u32 animation (0xFFFFFFFF:
// remove the shot), u32 flags (bit 0: mirrored), float rotation (radians, layer +0x50), float x scale (+0x38), float y
// scale (+0x3C). The shot follows its row every frame by velocity (the exe moves shots by +0x64/+0x68 px/s; the body's
// own gravity and walking never run). Hit boxes come from the frame shown.
#pragma once
#include <unordered_map>
#include "cotm_common.h"

namespace cotm_puppet {
using namespace cotm;

constexpr uint32_t kRemove = 0xFFFFFFFF;

struct State { std::unordered_map<uint32_t, uint32_t> rows; };   // shot -> its row's address

// As the small worms draw: the body sprite +0x258 shows; the setup's extra layers (+0x268..+0x26C) hidden. Legion's
// laser (dllshotRegionLaser 0x83911FA4 / 0x839123B8) stretches its layers with +0x38/+0x3C and turns them with +0x50.
inline void Draw(uint8_t* base, uint32_t o, uint32_t anim, bool mirrored, uint32_t row) {
  if (const uint32_t s = Read(base, o + 0x258)) {
    base[s + 0x29] = 1;
    Float(base, s + 0x50, Float(base, row + 16));
    Float(base, s + 0x38, Float(base, row + 20));
    Float(base, s + 0x3C, Float(base, row + 24));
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

// Setup (slot 4), after the template's: a puppet takes its row; anything else stays Legion's body.
inline void Setup(PPCContext& ctx, uint8_t* base, Lock& lock, State*& state) {
  const uint32_t o = ctx.r3.u32;
  const uint32_t marker = Read(base, o + 0x21C);
  if (marker < 0x10000) return;
  const uint32_t row = (marker & ~0xFFu) + (marker & 0xFF) * 32;
  {
    Hold h(lock);
    Lazy(state).rows[o] = row;
  }
  Float(base, o + 0x64, 0.0f);
  Float(base, o + 0x68, 0.0f);
  const uint32_t anim = Read(base, row + 8);
  if (anim != kRemove) Draw(base, o, anim, Read(base, row + 12) & 1, row);
}

// Update (slot 9): follow the row; a removed row ends the shot (state 4: the body's update destroys it through vtable
// +0x158). `native` is the template's update.
template <typename Native>
void Update(PPCContext& ctx, uint8_t* base, Lock& lock, State*& state, Native native) {
  const uint32_t o = ctx.r3.u32;
  uint32_t row = 0;
  {
    Hold h(lock);
    auto& rows = Lazy(state).rows;
    auto it = rows.find(o);
    if (it != rows.end()) row = it->second;
  }
  if (!row) { native(ctx, base); return; }
  const uint32_t anim = Read(base, row + 8);
  if (anim == kRemove) {
    {
      Hold h(lock);
      Lazy(state).rows.erase(o);
    }
    Float(base, o + 0x64, 0.0f);
    Float(base, o + 0x68, 0.0f);
    Put(base, o + 0x324, 4);
    native(ctx, base);
    return;
  }
  const float dt = FrameTime(ctx);
  Float(base, o + 0x64, (Float(base, row + 0) - Float(base, o + 0x5C)) / dt);
  Float(base, o + 0x68, (Float(base, row + 4) - Float(base, o + 0x60)) / dt);
  Draw(base, o, anim, Read(base, row + 12) & 1, row);
}
}  // namespace cotm_puppet
