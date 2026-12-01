// bh_art.h: the sprite loader and draw the engine's hod.draw path uses (audit A1, 2026-12-01: moved here unchanged
// from glyphs.h, whose art still uses it). A sprite the Mod Loader serves as a game file (redirects.h), loaded with
// the game's own resource preload, found with its sprite lookup and drawn with its sprite draw on a scratch copy of a
// body sprite instance. Base-game functions only.
#pragma once

#include <algorithm>
#include <atomic>
#include <cmath>

#include "../gamecore.h"

namespace gc {

constexpr uint32_t kFnSpriteLookup = 0x823D2520, kFnSpriteDraw = 0x823D2648, kFnLoadResource = 0x82486F58;
constexpr uint32_t kResourceManager = 0x8291D920, kResourceRegistry = 0x8291D9C4;
constexpr uint32_t kSpriteBytes = 192, kScrLookup = 0, kScrSprite = 0xC0, kScrPath = 0x180, kScrBytes = 0x280;

struct Art {
  const char* id;          // the feature (logs, its guest block)
  const char* rel;         // the game path, "data/opd/skill/<x>/p_<x>00.opd"
  const char* names[4];    // the resource names the lookup may know it by (Dana's spellings, in her order)
  std::atomic<bool> on;    // decided at boot
  uint32_t frames;         // the file's frame count
  SRWLOCK lock;            // the guest block and the load state below
  int name_choice;         // the spelling that resolved (-1: none yet)
  uint32_t requested_for, found_for, attempts;   // resource manager of the last request, of the find; requests sent
  uint64_t since_ms;       // when the last request was sent (GetTickCount64: one clock, however many players update)
  bool gave_up;            // (4 requests sent for this manager, none found)
};
// at boot: is the art there, with every frame `last` names? (logs the answer)
static bool art_check(Art& a, uint32_t last, bool layout_ok) {
  InitializeSRWLock(&a.lock);
  a.name_choice = -1;
  std::wstring host;
  bool have = false;
#ifdef HOD_FEATURE_REDIRECTS
  have = redirects::game_file(a.rel, host);
#endif
  if (!layout_ok) return logf("%s: art settings refused: nothing is drawn", a.id), false;
  if (!have) return logf("%s: no art (%s is not there): nothing is drawn", a.id, a.rel), false;
  a.frames = opd_frames(host);
  if (!a.frames) return logf("%s: art %s is not a sprite file: nothing is drawn", a.id, a.rel), false;
  if (last >= a.frames)
    return logf("%s: art %s has %u frames, its layout needs %u: nothing is drawn", a.id, a.rel, (unsigned)a.frames,
                (unsigned)last + 1), false;
  logf("%s: art %s (%u frames)", a.id, a.rel, (unsigned)a.frames);
  a.on = true;
  return true;
}
static uint32_t art_scratch(Art& a, void* ctx, uint8_t* b) { return hub::block(a.id, kScrBytes, ctx, b); }
static uint32_t fnv1(const char* s) {   // (825BFF28: FNV-1 of a resource name, case-sensitive)
  uint32_t h = 0x811C9DC5u;
  for (; *s; s++) h = (h * 0x01000193u) ^ (uint8_t)*s;
  return h;
}
// the loaded sprite resource, or 0 (a.lock held)
static uint32_t art_resource(Art& a, void* ctx, uint8_t* b, uint32_t body) {
  uint32_t s = art_scratch(a, ctx, b);
  if (!s || !body) return 0;
  int first = a.name_choice >= 0 ? a.name_choice : 0, last = a.name_choice >= 0 ? a.name_choice + 1 : 4;
  for (int k = first; k < last; k++) {
    uint32_t lookup = s + kScrLookup;
    if (!gcopy(b, lookup, body, kSpriteBytes)) return 0;
    b[lookup] = 1;   // (the scratch block is our own guest memory)
    wr(b, lookup + 8, fnv1(a.names[k]));
    wr(b, lookup + 12, 0);
    wr(b, lookup + 0xA0, 0);
    uint64_t args[1] = {lookup};
    if (!hub::call(ctx, b, kFnSpriteLookup, args, 1)) return 0;
    if (uint32_t res = rd(b, lookup + 12)) {
      if (a.name_choice < 0) logf("%s: art found as \"%s\"", a.id, a.names[k]);
      a.name_choice = k;
      return res;
    }
  }
  return 0;
}
// ask the game to load the sprite (its skill-resource preload, by its game path: the base data root, where the
// Mod Loader serves it) for the current resource manager (a.lock held)
static void art_request(Art& a, void* ctx, uint8_t* b) {
  uint32_t manager = rd(b, kResourceManager), s = art_scratch(a, ctx, b);
  if (!manager || !rd(b, kResourceRegistry) || !s) return;
  if (a.requested_for != manager) a.attempts = 0, a.gave_up = false;
  a.requested_for = manager;
  a.since_ms = GetTickCount64();
  a.attempts++;
  size_t n = strlen(a.rel);
  if (n + 1 > kScrBytes - kScrPath) return;
  memcpy(b + s + kScrPath, a.rel, n + 1);
  uint64_t args[2] = {s + kScrPath, 0};
  hub::call(ctx, b, kFnLoadResource, args, 2);
  logf("%s: art requested (attempt %u)", a.id, (unsigned)a.attempts);
}
// once per player update while the glyph is equipped or its effect is up: load the sprite with the stage, and look for
// it once a second after a request until it is found (at most 4 requests a stage: a request sent while the stage is
// still loading can be dropped, Dana's KeepLoaded)
static void art_keep(Art& a, void* ctx, uint8_t* b, uint32_t owner, float /*dt*/) {
  if (!a.on.load(std::memory_order_relaxed)) return;
  AcquireSRWLockExclusive(&a.lock);
  uint32_t manager = rd(b, kResourceManager);
  if (manager && a.found_for != manager) {
    if (a.requested_for != manager) {
      art_request(a, ctx, b);
    } else if (!a.gave_up && GetTickCount64() - a.since_ms >= 1000) {
      if (art_resource(a, ctx, b, rd(b, owner + 0x2C))) a.found_for = manager;
      else if (a.attempts < 4) art_request(a, ctx, b);
      else a.gave_up = true;   // (given up for this stage)
    }
  }
  ReleaseSRWLockExclusive(&a.lock);
}
// one frame on a scratch copy (scr: a kScrBytes guest block) of the sprite instance `body`, its resource swapped for
// res (0: the instance's own, a body sprite's frames: Familiars G1), pivot at the frame origin; depth (NaN: the
// instance's own) is kept at or above the instance's own, list (0xFF: the instance's own) only raises the instance's
// own render list (Familiars G2); palette_row (-1: row 0) is the instance's palette row byte +0x55 (the compiled
// Nathan's layer_sprite). The game's draw skips a frame past the resource's count (823D1660). Returns the draw's
// packet (its 4 vertices at +424), or 0
static uint32_t copy_draw(void* ctx, uint8_t* b, uint32_t scr, uint32_t body, uint32_t res, uint32_t frame, float x,
                          float y, float sx, float sy, float opacity, bool additive, float rotation = 0, bool flip = false,
                          uint32_t rgb = 0xFFFFFF, int16_t pivot_x = 0, int16_t pivot_y = 0, float depth = NAN,
                          uint32_t list = 0xFF, int palette_row = -1) {
  if (!scr || !std::isfinite(x) || !std::isfinite(y) || !std::isfinite(sx) || !std::isfinite(sy) || !std::isfinite(rotation))
    return 0;
  double rx = std::round((double)x), ry = std::round((double)y);
  if (rx < INT32_MIN || rx > INT32_MAX || ry < INT32_MIN || ry > INT32_MAX) return 0;
  uint32_t spr = scr + kScrSprite;
  if (!gcopy(b, spr, body, kSpriteBytes)) return 0;
  if (res) wr(b, spr + 12, res);
  if (!rd(b, spr + 12)) return 0;
  b[spr + 0x54] = b[spr + 0x55] = 0;
  if (palette_row > 0 && palette_row <= 255) b[spr + 0x55] = (uint8_t)palette_row;
  wr(b, spr + 0xA0, 0);
  b[spr + 0xA4] = 1;
  b[spr + 0x1C] = flip ? 1 : 0;
  hubcore::wr16(b, spr + 116, (uint16_t)pivot_x);   // (pivot shifts, subtracted by the renderer: 0 = the frame origin;
  hubcore::wr16(b, spr + 118, (uint16_t)pivot_y);   //  the behaviour engine's pivot_x / pivot_y, shieldrod.h's art)
  wrf(b, spr + 0x28, sx);
  wrf(b, spr + 0x2C, sy);
  wrf(b, spr + 80, 1);
  b[spr + 140] = additive ? 1 : 0;
  wrf(b, spr + 48, 0);
  wrf(b, spr + 52, 0);
  wrf(b, spr + 56, rotation);
  if (std::isfinite(depth) && depth > rdf(b, spr + 0x60)) wrf(b, spr + 0x60, depth);   // (the draw's depth, f32)
  if (list != 0xFF && rd(b, spr + 0x78) < list) wr(b, spr + 0x78, list);   // (its render list, familiars.h's rule)
  // (823D2648 copies r8 to each vertex, RRGGBBAA: the blend shader takes its opacity from the low byte; r7 2 = mirrored)
  uint32_t alpha = (uint32_t)std::lround(255 * std::clamp(opacity, 0.0f, 1.0f));
  uint64_t args[7] = {spr, frame, (uint32_t)(int32_t)rx, (uint32_t)(int32_t)ry, flip ? 2u : 0u, (rgb & 0xFFFFFF) << 8 | alpha, 0},
           r3 = 0;
  return hub::call(ctx, b, kFnSpriteDraw, args, 7, &r3) ? (uint32_t)r3 : 0;
}
// one frame of the art at a world position (a.lock held): the body's sprite instance copied, its resource swapped,
// pivot at the frame origin; returns the draw's packet (its 4 vertices at +424), or 0
static uint32_t art_draw(Art& a, void* ctx, uint8_t* b, uint32_t body, uint32_t res, uint32_t frame, float x, float y,
                         float sx, float sy, float opacity, bool additive, float rotation = 0, bool flip = false,
                         uint32_t rgb = 0xFFFFFF, int16_t pivot_x = 0, int16_t pivot_y = 0, float depth = NAN,
                         uint32_t list = 0xFF, int palette_row = -1) {
  if (frame >= a.frames || !res) return 0;
  return copy_draw(ctx, b, art_scratch(a, ctx, b), body, res, frame, x, y, sx, sy, opacity, additive, rotation, flip, rgb,
                   pivot_x, pivot_y, depth, list, palette_row);
}

}  // namespace gc
