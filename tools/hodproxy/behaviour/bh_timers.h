// bh_timers.h: a mod's timers (spec §5.10, §5.11, v0.15/v0.17): hod.after(s, fn) / hod.every(s, fn) in Lua, the
// after/every/cancel imports in WASM (bh_api.h). Plain C, kept in the Mod record (no allocation):
//   - at most 256 per mod (Lua and WASM together); s ≥ 1/60 and at most a year, counted in 60 Hz ticks of the mod's
//     clock (rounded up), which advances only when the engine runs the mod's timers from the tick (timers_run in
//     bh_api.h: a paused game doesn't advance it);
//   - a timer fires at the first tick on or after its due tick, each its own entry with the handler budget, in
//     (due, id) order; `every` is rescheduled before it runs (one firing per tick at most: no catch-up bursts);
//   - registrations rule (v0.15/v0.17): a Lua timer made in an entry that is stopped (any stop, time stops too) is
//     discarded when the outermost entry ends; WASM stops are fatal, so WASM timers need no such step;
//   - timers made outside the mod's load last until the stage ends (dropped at stage_end and at the next
//     stage_start, like stage_start's hod.on registrations); those made at load last for the start;
//   - a dead Lua timer keeps its registry reference until a protected call releases it (luaL_unref writes the
//     registry; the unprotected-raise rule above lm_call): hod.cancel does it at once, the rest is swept at the next
//     timers_run or registration.
#pragma once
#include <cstdint>

namespace bh {

static const int kMaxTimers = 256;   // per mod (spec §5.11)
static const double kTimerHz = 60.0;
static const double kTimerMaxSeconds = 365.0 * 86400.0;

enum TimerKind : uint8_t { TK_FREE = 0, TK_LUA, TK_WASM };

struct Timer {
  uint32_t id;       // never 0 for a timer in use; ids are not reused within a start
  TimerKind kind;
  bool stage;        // made outside the load: dropped at the stage's end
  bool pending;      // Lua: made in the running outermost entry, kept only if it ends without a stop
  bool dead;         // cancelled, fired (after) or discarded: waiting for its reference to be released (Lua)
  int fn_ref;        // Lua: the function's registry reference
  void* fn;          // WASM: the callback (IM3Function, from the module's table at registration)
  void* wasm_mod;    // WASM: its module (WasmMod*)
  int64_t due;       // tick
  int64_t period;    // ticks (every), 0 (after)
};

struct TimerSet {
  Timer t[kMaxTimers];
  int64_t now;         // the mod's tick count
  uint32_t next_id;
  int npending;        // Lua timers waiting for their entry's end
  int ndead;           // Lua timers whose reference waits to be released
};

static inline void timers_init(TimerSet& s) {
  for (int i = 0; i < kMaxTimers; i++) s.t[i] = {};
  s.now = 0;
  s.next_id = 1;
  s.npending = 0;
  s.ndead = 0;
}

// Seconds to ticks (≥1), or -1 when s is out of range (NaN, under 1/60 s, over a year)
static inline int64_t timer_ticks(double s) {
  if (!(s >= 1.0 / kTimerHz - 1e-9) || !(s <= kTimerMaxSeconds)) return -1;
  double t = s * kTimerHz - 1e-6;
  int64_t n = (int64_t)t;
  if ((double)n < t) n++;
  return n < 1 ? 1 : n;
}

// A free slot (TK_FREE), or -1. Dead slots are not free until their reference is released.
static inline int timers_free_slot(const TimerSet& s) {
  for (int i = 0; i < kMaxTimers; i++)
    if (s.t[i].kind == TK_FREE) return i;
  return -1;
}

static inline int timers_find(const TimerSet& s, uint32_t id) {
  if (!id) return -1;
  for (int i = 0; i < kMaxTimers; i++)
    if (s.t[i].kind != TK_FREE && !s.t[i].dead && s.t[i].id == id) return i;
  return -1;
}

// Marks a timer dead (Lua: its reference waits for a release) or frees it (WASM)
static inline void timer_kill(TimerSet& s, int i) {
  Timer& t = s.t[i];
  if (t.kind == TK_FREE || t.dead) return;
  if (t.pending) {
    t.pending = false;
    s.npending--;
  }
  if (t.kind == TK_WASM) {
    t = {};
    return;
  }
  t.dead = true;
  s.ndead++;
}

// The outermost Lua entry ended (lm_call): its pending timers are kept (ok) or discarded (a stop)
static inline void timers_settle(TimerSet& s, bool ok) {
  if (!s.npending) return;
  for (int i = 0; i < kMaxTimers && s.npending; i++) {
    Timer& t = s.t[i];
    if (!t.pending) continue;
    if (ok) {
      t.pending = false;
      s.npending--;
    } else {
      timer_kill(s, i);
    }
  }
}

// The stage ended (or a new one starts): the timers made outside the load go
static inline void timers_stage_clear(TimerSet& s) {
  for (int i = 0; i < kMaxTimers; i++)
    if (s.t[i].kind != TK_FREE && s.t[i].stage) timer_kill(s, i);
}

}  // namespace bh
