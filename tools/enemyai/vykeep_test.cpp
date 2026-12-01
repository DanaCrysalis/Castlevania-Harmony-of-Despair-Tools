// Services::vy_keep (hodai_exe.h think): beside its own AI, the vertical speed a class's own think drops while the
// AI's jump is in the air (the Dead Warrior's skid, state 2) is put back; nothing else changes. Built and run by
// vykeep_test.py. A fake guest memory, an own think that plays halfh's skid write ((vx, vy) = (side, 0) x speed, then
// its think end's + 5.0 while airborne) or a plain one (+ 5.0 only).
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <vector>
#include "hodai_exe.h"

static std::vector<uint8_t> mem(0x20000);
static bool g_ground = false;
static bool ok_fn(uint8_t*, uint32_t a, uint32_t n, uint32_t) { return a + n <= mem.size(); }
static void dummy(void*, uint8_t*) {}
static bool call_fn(void*, uint8_t*, hodexe::GuestFn fn, const uint64_t*, int, const double*, uint64_t* r3) {
  if (fn == dummy) { *r3 = g_ground ? 0 : 1; return true; }
  return false;
}

static int fails = 0;
static void expect(const char* what, float got, float want) {
  if (got != want) { std::printf("FAIL %s: vy %g, want %g\n", what, got, want); fails++; }
}

int main() {
  const uint8_t blob[] = {72, 65, 73, 49, 1, 1, 0, 0, 0, 0, 0, 0, 7, 0, 66, 200, 0, 0, 11, 13};   // state a: wait 100
  hodai::Program prg;
  if (!prg.load(blob, sizeof blob)) { std::printf("FAIL program\n"); return 1; }
  uint8_t* base = mem.data();
  const uint32_t obj = 0x1000, st = 0xF3A4;
  hodexe::Services sv;
  sv.ok = ok_fn;
  sv.call = call_fn;
  sv.on_ground = dummy;
  sv.air_f = 5.0;
  sv.vy_keep_off = st;
  sv.vy_keep_states = 1u << 2;
  hodexe::ClassInfo ci;
  hodexe::Enemy e;
  base[obj + hodexe::kActivated] = 1;
  e.started = true;
  hodai::start(prg, e.vm);
  bool skid = true;
  auto own = [&]() {   // halfh's think: state 2's write when skid, then + 5.0 while airborne
    float vy = hodexe::ldf(base, obj + hodexe::kVelY);
    if (skid && hodexe::ld32(base, obj + st) == 2) vy = 0.0f * 240.0f;
    if (!g_ground) vy += 5.0f;
    hodexe::stf(base, obj + hodexe::kVelY, vy);
  };
  auto run = [&](uint32_t state, float vy, int mode = hodexe::MODE_EXTEND) {
    hodexe::st32(base, obj + st, state);
    hodexe::stf(base, obj + hodexe::kVelY, vy);
    hodexe::think(nullptr, base, obj, 1.0 / 60, mode, prg, e, sv, ci, own);
    return hodexe::ldf(base, obj + hodexe::kVelY);
  };
  e.flight = true;
  expect("skid while rising", run(2, -200.0f), -195.0f);
  expect("walk while rising", run(1, -200.0f), -195.0f);
  skid = false;
  expect("skid sub-state 0 (no write)", run(2, -200.0f), -195.0f);
  expect("no write that leaves 0 (vy -5 + 5)", run(2, -5.0f), 0.0f);
  skid = true;
  expect("skid write at vy -5", run(2, -5.0f), 0.0f);
  expect("skid write at vy -10", run(2, -10.0f), -5.0f);
  {   // (a write in a state outside the mask stands)
    auto keep = sv.vy_keep_states;
    sv.vy_keep_states = 1u << 3;
    expect("write outside the mask", run(2, -200.0f), 5.0f);
    sv.vy_keep_states = keep;
  }
  expect("skid while falling", run(2, 120.0f), 125.0f);
  e.lift = true;   // (the think after the jump: the game still says standing)
  g_ground = true;
  expect("lift think", run(2, -380.0f), -380.0f);
  e.lift = false;
  expect("landed", run(2, 40.0f), 0.0f);
  if (e.flight) { std::printf("FAIL flight not ended on landing\n"); fails++; }
  g_ground = false;
  expect("no jump in flight", run(2, -200.0f), 5.0f);
  e.flight = true;
  sv.vy_keep_off = 0;
  expect("class without vy_keep", run(2, -200.0f), 5.0f);
  sv.vy_keep_off = st;
  e.flight = true;
  expect("mode 2 (its think does not run)", run(2, -200.0f, hodexe::MODE_REPLACE), -200.0f);
  e.flight = true;
  base[obj + hodexe::kDying] = 1;
  run(2, -200.0f);
  if (e.flight) { std::printf("FAIL flight not ended when dying\n"); fails++; }
  base[obj + hodexe::kDying] = 0;
  std::printf(fails ? "%d failed\n" : "vykeep: all passed\n", fails);
  return fails ? 1 : 0;
}
