// bh_boxes.h: the enemy hurt-box table (Familiars G3 hod.enemy_boxes and G11 the strike's `target`; plan
// FAMILIARS_BEHAVIOUR_PLAN.md §2). Plain data, no guest memory: features.h fills it from 823C4C40 inside the collision
// lock (the shape's bounds read there, gc::shape_bounds) and reads it for the queries and the strike's prepare; the
// tests drive it directly. One record per enemy body part: a registration whose handle and part match a record whose
// centre lies within 8 px updates that record (the compiled familiars.h cache's rule), else it takes a free or the
// oldest record. `part` is a small number for the registration's call site and record flags, the same from frame to
// frame for one body part (1-255; 0 once 255 pairs are known this session). The lock is a leaf lock: nothing calls
// the game or a script while holding it.
#pragma once
#include <windows.h>
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace bhbox {

struct Bounds {
  int kind = 0;   // 1 rect, 2 circle, 3 quad (0: none)
  float x0 = 0, y0 = 0, x1 = 0, y1 = 0;   // the shape's bounds (world)
  float cx = 0, cy = 0;                   // its centre (rect middle, circle centre, the quad's vertex average)
};
struct Box {
  uint32_t handle;   // the enemy's game handle (the registration's owner when that is an enemy, else its source)
  Bounds bd;
  bool guard;        // the record's guard bit (0x10: it guards, no damage)
  uint16_t part;
  uint64_t seen;     // GetTickCount64 at its last registration (0: free)
};
constexpr int kBoxes = 512, kParts = 255;
constexpr uint64_t kFreshMs = 100;   // (a box not registered again within 100 ms is gone)
constexpr float kSameBox = 8;

static Box g_box[kBoxes];
static uint32_t g_part_key[kParts][2];   // (call site, flags) of part i + 1
static int g_nparts;
static SRWLOCK g_lk = SRWLOCK_INIT;

static bool bounds_ok(const Bounds& b) {
  return b.kind >= 1 && b.kind <= 3 && std::isfinite(b.x0) && std::isfinite(b.y0) && std::isfinite(b.x1) &&
         std::isfinite(b.y1) && std::isfinite(b.cx) && std::isfinite(b.cy) && b.x0 <= b.x1 && b.y0 <= b.y1;
}
// (the lock held exclusively)
static uint16_t part_locked(uint32_t caller, uint32_t flags) {
  for (int i = 0; i < g_nparts; i++)
    if (g_part_key[i][0] == caller && g_part_key[i][1] == flags) return (uint16_t)(i + 1);
  if (g_nparts >= kParts) return 0;
  g_part_key[g_nparts][0] = caller, g_part_key[g_nparts][1] = flags;
  return (uint16_t)++g_nparts;
}
// One hurt registration (the collision lock's thread; any game thread)
static void record(uint32_t handle, uint32_t caller, uint32_t flags, const Bounds& bd, uint64_t now) {
  if (!handle || !bounds_ok(bd) || !now) return;
  AcquireSRWLockExclusive(&g_lk);
  uint16_t part = part_locked(caller, flags);
  Box *slot = nullptr, *same = nullptr;
  float closest = kSameBox * kSameBox;
  for (Box& s : g_box) {
    if (s.seen && s.handle == handle && s.part == part) {
      float dx = s.bd.cx - bd.cx, dy = s.bd.cy - bd.cy, d = dx * dx + dy * dy;
      if (d <= closest) closest = d, same = &s;
    }
    if (!slot || !s.seen || (slot->seen && s.seen < slot->seen)) slot = &s;   // (free, or the oldest)
  }
  if (same) slot = same;
  *slot = Box{handle, bd, (flags & 0x10) != 0, part, now};
  ReleaseSRWLockExclusive(&g_lk);
}
// hod.enemy_boxes: the fresh boxes that meet [x - hw, x + hw] x [y - hh, y + hh] (or, only != 0, every fresh box of
// that handle), nearest the point first; alive(handle) leaves dead enemies out (called under the leaf lock: plain
// reads only). Returns the count written (≤ max)
template <class Alive>
static int query(float x, float y, float hw, float hh, uint32_t only, uint64_t now, Box* out, int max, Alive alive) {
  float dist[kBoxes];   // (indices and distances only: no thread_local, a small stack)
  uint16_t order[kBoxes];
  int n = 0, k = 0;
  AcquireSRWLockShared(&g_lk);
  for (int i = 0; i < kBoxes; i++) {
    const Box& s = g_box[i];
    if (!s.seen || s.seen + kFreshMs < now || (only && s.handle != only)) continue;
    if (!only && (s.bd.x1 < x - hw || s.bd.x0 > x + hw || s.bd.y1 < y - hh || s.bd.y0 > y + hh)) continue;
    if (!alive(s.handle)) continue;
    float dx = (std::max)({s.bd.x0 - x, 0.0f, x - s.bd.x1}), dy = (std::max)({s.bd.y0 - y, 0.0f, y - s.bd.y1});
    dist[i] = dx * dx + dy * dy, order[n++] = (uint16_t)i;
  }
  std::stable_sort(order, order + n, [&](uint16_t a, uint16_t b) { return dist[a] < dist[b]; });
  k = (std::min)(n, max);
  for (int i = 0; i < k; i++) out[i] = g_box[order[i]];
  ReleaseSRWLockShared(&g_lk);
  return k;
}
// The strike's prepare (G11, the compiled thunk_prepare's contact target): handle's nearest fresh box that meets the
// point (x, y) grown by hw, hh, its top clipped at min_y (a box wholly above min_y is skipped); a guarding box only
// when the enemy has no fresh box that does not guard. Found: the aim point (a rect: the point clamped into the box,
// 8 px in from its edges where it is wide enough; a circle or quad: its centre, y clamped into the clipped box).
// The caller checks the enemy is alive
static bool aim(uint32_t handle, float x, float y, float hw, float hh, float min_y, uint64_t now, float* ax, float* ay) {
  if (!handle || !std::isfinite(x) || !std::isfinite(y)) return false;
  bool found = false, open = false;
  Bounds best;
  float nearest = INFINITY;
  AcquireSRWLockShared(&g_lk);
  for (const Box& s : g_box)
    if (s.seen && s.seen + kFreshMs >= now && s.handle == handle && !s.guard) open = true;
  for (const Box& s : g_box) {
    if (!s.seen || s.seen + kFreshMs < now || s.handle != handle || (open && s.guard)) continue;
    Bounds b = s.bd;
    b.y0 = (std::max)(b.y0, min_y);
    if (b.y0 > b.y1) continue;
    if (x < b.x0 - hw || x > b.x1 + hw || y < b.y0 - hh || y > b.y1 + hh) continue;
    float dx = (std::max)({b.x0 - x, 0.0f, x - b.x1}), dy = (std::max)({b.y0 - y, 0.0f, y - b.y1}), d = dx * dx + dy * dy;
    if (d < nearest) nearest = d, best = b, found = true;
  }
  ReleaseSRWLockShared(&g_lk);
  if (!found) return false;
  if (best.kind != 1) {
    *ax = best.cx, *ay = std::clamp(best.cy, best.y0, best.y1);
    return true;
  }
  float mx = (std::min)(8.0f, (best.x1 - best.x0) * .5f), my = (std::min)(8.0f, (best.y1 - best.y0) * .5f);
  *ax = std::clamp(x, best.x0 + mx, best.x1 - mx), *ay = std::clamp(y, best.y0 + my, best.y1 - my);
  return true;
}

}  // namespace bhbox
