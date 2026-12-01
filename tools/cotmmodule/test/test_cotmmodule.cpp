// Host test of the CotM module code (tools/cotmmodule/src): all ten module sources compiled into one program against
// the SDK's headers with fake game functions, on a fake guest memory (4 GB reserved, pages committed on first touch).
// It checks the pure logic of the port: the exe guard and its fallback to the template's code, the preload and fire
// requests (categories, IDs, attributes, markers, power), the Poison Worm's creep / release cap / hit chunks / death,
// its shot's debris and lifetime, its soul's throw, Cerberus's bank name, preloads, wake, beam rotation sign and death
// hand-over, the puppet shots, the orb spell's wait / cast / bolt pieces, the Skeleton Bomber's walk / throw / death and
// its soul's "end now". Run by test_cotmmodule.py (it compiles this with the modules' own compiler flags).
#define COTM_MODULE_HEADER "fake_init.h"
#define COTM_HARNESS
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <unordered_map>
#include <vector>
#include "../src/pworm_module.cpp"
#include "../src/pworm_shot.cpp"
#include "../src/pworm_soul.cpp"
#include "../src/cerbs_module.cpp"
#include "../src/cerbs_shot.cpp"
#include "../src/cerbs_soul.cpp"
#include "../src/cerbs_spell.cpp"
#include "../src/sbomb_module.cpp"
#include "../src/sbomb_shot.cpp"
#include "../src/sbomb_soul.cpp"

using cotm::Read;
using cotm::Put;
using cotm::Float;

static uint8_t* B;
static int g_fail, g_pass;
#define CHECK(c, what) do { if (c) ++g_pass; else { ++g_fail; std::printf("FAIL  %s (line %d)\n", what, __LINE__); } } while (0)

static LONG CALLBACK commit_on_touch(EXCEPTION_POINTERS* e) {
  if (e->ExceptionRecord->ExceptionCode != EXCEPTION_ACCESS_VIOLATION) return EXCEPTION_CONTINUE_SEARCH;
  auto a = (uint8_t*)e->ExceptionRecord->ExceptionInformation[1];
  if (a < B || a >= B + (1ull << 32)) return EXCEPTION_CONTINUE_SEARCH;
  return VirtualAlloc((void*)((uintptr_t)a & ~0xFFFull), 0x1000, MEM_COMMIT, PAGE_READWRITE) ? EXCEPTION_CONTINUE_EXECUTION
                                                                                              : EXCEPTION_CONTINUE_SEARCH;
}

// ---- fake game functions (rex::runtime::ResolveIndirectFunction)
static std::unordered_map<uint32_t, PPCFunc*> g_fn;
static std::unordered_map<uint32_t, int> g_calls;
static void noop(PPCContext&, uint8_t*) {}
namespace rex::runtime {
PPCFunc* ResolveIndirectFunction(uint32_t a) {
  ++g_calls[a];
  auto it = g_fn.find(a);
  return it == g_fn.end() ? &noop : it->second;
}
}

// the game allocator the modules' globals point at: a bump allocator
static constexpr uint32_t kFakeAlloc = 0x82FF0000, kFakeFree = 0x82FF0010;
static uint32_t g_heap = 0x48000000;
static void fake_alloc(PPCContext& c, uint8_t*) { const uint32_t n = (c.r3.u32 + 15) & ~15u; c.r3.u64 = g_heap; g_heap += n; }
// the floor query: a flat floor at g_floor_y (the px up out of it, negative), nothing elsewhere
static int g_floor_y = 1 << 30;
static void fake_floor(PPCContext& c, uint8_t*) {
  const int32_t y = int32_t(c.r4.u32);
  c.r3.u64 = uint32_t(y >= g_floor_y ? -(y - g_floor_y + 1) : 0);
}
// the ceiling and wall queries: open everywhere, unless g_solid_x is set (walls from that x on)
static int g_solid_x = 1 << 30;
static void fake_open(PPCContext& c, uint8_t*) { c.r3.u64 = int32_t(c.r3.u32) >= g_solid_x ? 1 : 0; }
// the skill factory: records its arguments, makes nothing
static uint32_t g_factory_kind, g_factory_id, g_factory_owner;
static int g_factory_calls;
static void fake_factory(PPCContext& c, uint8_t*) {
  ++g_factory_calls, g_factory_kind = c.r3.u32, g_factory_id = c.r4.u32, g_factory_owner = c.r5.u32;
  c.r3.u64 = 0;
}

// ---- the templates' own functions, as fakes (counted)
static std::unordered_map<uint32_t, int> g_native;
static uint32_t g_factory_object;
#define NATIVE(a) extern "C" REX_FUNC(__imp__sub_##a) { ++g_native[0x##a]; }
extern "C" REX_FUNC(__imp__sub_876113F0) { ++g_native[0x876113F0]; ctx.r3.u64 = g_factory_object; }
NATIVE(876117E0) NATIVE(876115A0) NATIVE(876117E8)
NATIVE(87711AB8) NATIVE(87711D40)
NATIVE(87811D38)
extern "C" REX_FUNC(__imp__sub_87911488) { ++g_native[0x87911488]; ctx.r3.u64 = g_factory_object; }
NATIVE(87911A18) NATIVE(87911B08) NATIVE(87912090) NATIVE(87912548) NATIVE(87913798) NATIVE(87913810)
NATIVE(87A11AB8) NATIVE(87A11D40)
NATIVE(87B11D38)
NATIVE(87C11D38)
extern "C" REX_FUNC(__imp__sub_87D113F0) { ++g_native[0x87D113F0]; ctx.r3.u64 = g_factory_object; }
NATIVE(87D117E0) NATIVE(87D115A0) NATIVE(87D117E8)
NATIVE(87E11AB8) NATIVE(87E11D40)
NATIVE(87F11D38) NATIVE(87F12038)

static void exe_words(bool good) {
  for (const auto& w : cotm::kExeWords) Put(B, w.at, w.word);
  if (!good) Put(B, cotm::kExeWords[3].at, 0x60000000);   // (one word not the game's)
  cotm::g_exe_ok.store(-1);
}

// the request list of a module object: [(address of each request)]
static std::vector<uint32_t> requests(uint32_t o) {
  std::vector<uint32_t> out;
  const uint32_t b = Read(B, o + 0x1CC), e = Read(B, o + 0x1D0);
  for (uint32_t r = b; b && r + cotm::kRequest <= e; r += cotm::kRequest) out.push_back(r);
  return out;
}
static void clear_requests(uint32_t o) { Put(B, o + 0x1D0, Read(B, o + 0x1CC)); }
static int count_id(uint32_t o, uint32_t category, uint32_t id) {
  int n = 0;
  for (uint32_t r : requests(o)) n += Read(B, r + 0x10) == category && Read(B, r + 0x14) == id;
  return n;
}

static PPCContext g_ctx;
static PPCContext& call(uint32_t o, double dt = 1.0 / 60) {
  g_ctx.r3.u64 = o;
  g_ctx.f1.f64 = dt;
  g_ctx.r1.u64 = 0x70010000;
  return g_ctx;
}
#define RUN(fn, o) do { PPCContext& c_ = call(o); fn(c_, B); } while (0)

// a shot linked to its wrapper in the handle table (the orb spell, the bomb soul)
static constexpr uint32_t MGR = 0x41000000, TABLE = 0x41010000;
static void link_shot(unsigned index, uint32_t wrapper, uint32_t object, uint32_t owner, uint32_t flags = 0x08) {
  const uint32_t handle = 0x00010000u | index;
  Put(B, 0x8291D9F0, MGR), Put(B, MGR + 0xAC, TABLE);
  Put(B, TABLE + index * 16, handle), Put(B, TABLE + index * 16 + 4, wrapper);
  if (Read(B, MGR + 0xB0) < TABLE + (index + 1) * 16) Put(B, MGR + 0xB0, TABLE + (index + 1) * 16);
  Put(B, wrapper + 0x180, object), Put(B, wrapper + 0xA4, owner), Put(B, wrapper + 0x08, flags);
}

int main() {
  B = (uint8_t*)VirtualAlloc(nullptr, 1ull << 32, MEM_RESERVE, PAGE_READWRITE);
  if (!B) return std::printf("no guest memory\n"), 2;
  AddVectoredExceptionHandler(1, commit_on_touch);
  g_fn[kFakeAlloc] = &fake_alloc;
  g_fn[cotm::kFloorPush] = &fake_floor;
  g_fn[cotm::kSkillFactory] = &fake_factory;
  g_fn[cotm::kCeilingPush] = g_fn[cotm::kWallA] = g_fn[cotm::kWallB] = &fake_open;
  Put(B, 0x876314A4, kFakeAlloc), Put(B, 0x876314A8, kFakeFree);   // DLL_PWorm's allocator / free globals
  Put(B, 0x87931564, kFakeAlloc), Put(B, 0x87931568, kFakeFree);   // DLL_Cerbs's
  Put(B, 0x87D314A4, kFakeAlloc), Put(B, 0x87D314A8, kFakeFree);   // DLL_SBomb's
  Put(B, cotm::kStageMap, 0x42000000);

  // ---- the exe guard: unreadable words, a wrong word: the template's code runs
  constexpr uint32_t W = 0x40001000;
  cotm::g_exe_ok.store(-1);
  RUN(sub_876117E8, W);
  CHECK(g_native[0x876117E8] == 1 && !pworm::g_state, "guard: the exe's words unreadable: the Bat's update, no state made");
  CHECK(!cotm::ExeOk(B, "t"), "guard: unreadable words are not the game's");
  exe_words(false);
  CHECK(!cotm::ExeOk(B, "t"), "guard: one word that differs fails");
  RUN(sub_87D117E8, 0x40009000);
  CHECK(g_native[0x87D117E8] == 1, "guard: the bomber falls back to the Bat's update");
  RUN(sub_87913F90, 0x40030000);
  CHECK(g_ctx.r3.u32 == 0x87902D4C, "guard: the voice bank's name is answered whatever the guard says");
  exe_words(true);
  CHECK(cotm::ExeOk(B, "t"), "guard: the v0.6.0 words pass");
  CHECK(cotm::BlWord(0x823C2D84, 0x827566A4) == 0x48393921u, "BlWord: bl forward");

  // ---- Poison Worm: factory, slot 1's preload, poison, creep, releases, the cap, hits, death
  g_factory_object = W;
  RUN(sub_876113F0, 0);
  RUN(sub_876117E0, W);
  RUN(sub_876117E0, W);
  CHECK(count_id(W, 0xB, 0x4050) == 1 && Read(B, requests(W)[0] + 0x28) == 0x40000042 && B[requests(W)[0] + 0x30] == 1,
        "worm: one preload request for shot (11, 0x4050), only on the first slot-1 call after the factory");
  RUN(sub_876117E0, 0);
  CHECK(requests(W).size() == 1, "worm: slot 1 on another object (the startup table's r3 = 0) queues nothing");
  Put(B, W + 0x1DC, 0x40000029);
  RUN(sub_876115A0, W);
  CHECK(Read(B, W + 0x1DC) == 0x40004029, "worm: setup ORs poison 0x4000 into the body flags");
  clear_requests(W);
  Float(B, W + 0xA4, 100), Float(B, W + 0xA8, 100), Float(B, W + 0x9C, 150), Float(B, W + 0xA0, 200);
  Float(B, W + 0x1F0, 10.0f);
  RUN(sub_876117E8, W);
  CHECK(Float(B, W + 0xAC) == 7.5f && Float(B, W + 0xB0) == 0.0f, "worm: creeps toward the player at 7.5 px/s");
  {
    const auto rs = requests(W);
    CHECK(rs.size() == 1 && Read(B, rs[0] + 0x14) == 0x4050 && Read(B, rs[0] + 0x28) == 0x40004042 &&
          Read(B, rs[0] + 0x18) <= 1 && Float(B, rs[0] + 0x24) == 6.0f && B[rs[0] + 0x30] == 0 &&
          Float(B, rs[0] + 0x04) >= 124 && Float(B, rs[0] + 0x04) <= 128,
          "worm: the player below releases a small worm (poison, power x0.6, 24-28 px below, the registry path)");
  }
  for (int k = 0; k < 1200; ++k) RUN(sub_876117E8, W);
  {
    int worms = 0;
    for (uint32_t r : requests(W)) worms += Read(B, r + 0x18) <= 1;
    CHECK(worms == 12, "worm: at most 12 shots within their 20 s");
    CHECK(Float(B, W + 0xAC) == 7.5f, "worm: never past its home range at once (the player is 50 px away)");
  }
  for (int k = 0; k < 1300; ++k) RUN(sub_876117E8, W);
  {
    int worms = 0;
    for (uint32_t r : requests(W)) worms += Read(B, r + 0x18) <= 1;
    CHECK(worms > 12 && worms <= 36,"worm: shots past their lifetime free the cap again");
  }
  clear_requests(W);
  B[W + 0x44D2] = 1;
  RUN(sub_876117E8, W);
  {
    int chunks = 0;
    for (uint32_t r : requests(W)) chunks += (Read(B, r + 0x18) == 2 || Read(B, r + 0x18) == 3) && Read(B, r + 0x28) == 0x40000000;
    CHECK(B[W + 0x44D2] == 0 && chunks == 3 && g_native[0x876117E8] == 1, "worm: a hit is absorbed and throws 3 harmless chunks");
  }
  clear_requests(W);
  Float(B, W + 0x9C, 1000);   // (the player away: no more releases)
  B[W + 0x44D3] = 1, B[W + 0x229] = 1;
  for (int k = 0; k < 59; ++k) RUN(sub_876117E8, W);
  {
    int booms = 0, chunks = 0;
    for (uint32_t r : requests(W)) booms += Read(B, r + 0x18) == 4, chunks += Read(B, r + 0x18) == 2 || Read(B, r + 0x18) == 3;
    CHECK(g_native[0x876117E8] == 1 && B[W + 0x229] == 0 && booms == 10 && chunks == 10 && Float(B, W + 0xAC) == 0,
          "worm: its death: collision off, an explosion and a chunk every 6 ticks, the Bat waits");
  }
  RUN(sub_876117E8, W);
  RUN(sub_876117E8, W);
  CHECK(g_native[0x876117E8] >= 2 && pworm::S().worms.count(W) == 0, "worm: after 60 ticks the Bat's own death runs");

  // ---- the worm's shot: debris, crawl, lifetime, wall turns
  constexpr uint32_t WS = 0x40100000, SPR = 0x40108000;
  Put(B, WS + 0x258, SPR);
  Put(B, WS + 0x21C, 3);
  RUN(sub_87711AB8, WS);
  CHECK(Float(B, WS + 0x64) >= 30 && Float(B, WS + 0x64) <= 90 && Float(B, WS + 0x68) <= -90 &&
        Read(B, SPR) >= 0x60 && Read(B, SPR) <= 0x63 && B[SPR + 0x29] == 1, "worm shot: a chunk flies up and right");
  for (int k = 0; k < 80 && Read(B, WS + 0x324) != 4; ++k) RUN(sub_87711D40, WS);
  CHECK(Read(B, WS + 0x324) == 4 && g_native[0x87711D40] == 1, "worm shot: the chunk bursts, then the body's update destroys it");
  Put(B, WS + 0x21C, 1), B[WS + 0x330] = 1, Float(B, WS + 0x328, 1.0f), Put(B, WS + 0x324, 0);
  RUN(sub_87711AB8, WS);
  CHECK(Float(B, WS + 0x32C) == -9.375f && Float(B, WS + 0x64) == -9.375f && Read(B, SPR) == 0x70,
        "worm shot: a small worm crawls left at 9.375 px/s, falling frames first");
  Put(B, WS + 0x324, 1), Put(B, WS + 0x23C, 1);
  RUN(sub_87711D40, WS);
  CHECK(Float(B, WS + 0x32C) == 9.375f && B[WS + 0x330] == 0 && Read(B, SPR) == 0x72, "worm shot: turns at a wall");
  Float(B, WS + 0x31C, 25.0f), Put(B, WS + 0x324, 1);
  RUN(sub_87711D40, WS);
  CHECK(Read(B, WS + 0x324) == 2, "worm shot: past 20 s it dies with its spray");

  // ---- the worm's soul
  constexpr uint32_t SO = 0x40110000;
  Put(B, SO + 0x318, 0), Float(B, SO + 0x324, -1.0f), B[SO + 0x204] = 4, Float(B, SO + 0x5C, 50), Float(B, SO + 0x60, 80);
  RUN(sub_87811D38, SO);
  CHECK(Float(B, SO + 0x64) == -90 && Float(B, SO + 0x68) == -210 && Float(B, SO + 0x32C) == 10 &&
        Float(B, SO + 0x5C) == 30 && Float(B, SO + 0x60) == 40, "worm soul: thrown from the hand, 8 + 0.5 x level s");
  Put(B, SO + 0x318, 2);
  RUN(sub_87811D38, SO);
  CHECK(Float(B, SO + 0x64) == -24, "worm soul: crawls at 24 px/s");

  // ---- Cerberus
  constexpr uint32_t C = 0x40200000, LAYERS = 0x40210000;
  RUN(sub_87911A18, C);
  CHECK(count_id(C, 0xB, 0x4068) == 0 && g_native[0x87911A18] == 1,
        "cerb: slot 1 on an object the factory did not make: Legion's preloads only");
  g_factory_object = C;
  RUN(sub_87911488, 0);
  CHECK(g_native[0x87911488] == 1 && g_ctx.r3.u32 == C, "cerb: the factory runs Legion's and returns its object");
  RUN(sub_87911A18, C);
  RUN(sub_87911A18, C);
  CHECK(count_id(C, 0xB, 0x4068) == 1 && count_id(C, 8, 26) == 1 && g_native[0x87911A18] == 3,
        "cerb: slot 1 queues the beam's (11, 0x4068) and the Lightning Orb's (8, 26) preloads once");
  clear_requests(C);
  RUN(sub_87911488, 0);   // a second Cerberus made at the same address (the next chapter, the next play)
  RUN(sub_87911A18, C);
  CHECK(count_id(C, 0xB, 0x4068) == 1 && count_id(C, 8, 26) == 1,
        "cerb: a later Cerberus at the same address gets its preloads again");
  clear_requests(C);
  g_factory_object = 0;
  Put(B, C + 0x2C8, LAYERS);
  B[LAYERS + 0x29] = 0;
  for (int k = 1; k <= 30; ++k) B[LAYERS + 0x84 * k + 0x29] = 1;
  RUN(sub_87912090, C);
  CHECK(B[LAYERS + 0x29] == 1 && B[LAYERS + 0x84 + 0x29] == 0 && B[LAYERS + 0x84 * 30 + 0x29] == 0,
        "cerb: draw setup shows layer 0, hides Legion's 30 corpse layers");
  RUN(sub_87911B08, C);
  g_floor_y = 500;
  Float(B, C + 0xA4, 1000), Float(B, C + 0xA8, 500), Float(B, C + 0x9C, 2000), Float(B, C + 0xA0, 500);
  for (int k = 0; k < 60; ++k) RUN(sub_87912548, C);
  CHECK(cerbs::S().cerbs[C].mode == cerbs::kSleep && g_native[0x87912548] == 0 && Read(B, LAYERS) == cerbs::kFWalk,
        "cerb: asleep while the player is far; Legion's update never runs");
  Float(B, C + 0x9C, 1100);
  for (int k = 0; k < 40; ++k) RUN(sub_87912548, C);
  CHECK(cerbs::S().cerbs[C].mode == cerbs::kWalkLoop && cerbs::S().cerbs[C].awake && Read(B, LAYERS + 0x30) == 2,
        "cerb: the player near wakes it; it walks, facing right (mirrored)");
  {
    auto& c = cerbs::S().cerbs[C];
    c.facing = 1, c.angle = 0;
    cerbs::Beam(cerbs::Env{g_ctx, B, C}, c, 2);
    const uint32_t row = cerbs::Row(c, c.beam_vis);
    CHECK(c.beam_vis >= 0 && std::fabs(Float(B, row + 16) + 0.3926991f) < 1e-4f && Float(B, row + 20) == 6.25f &&
          Read(B, row + 8) == cerbs::kBeam + 1, "cerb: the beam's row turns by -atan2 (Dana's final sign -1), stretched to 400 px");
    int boxes = 0;
    for (uint32_t r : requests(C)) boxes += Read(B, r + 0x28) == cerbs::kBeamAttack;
    CHECK(boxes == 25, "cerb: 25 damaging box shots along the damaging beam");
    cerbs::Beam(cerbs::Env{g_ctx, B, C}, c, 0);
    CHECK(Read(B, row + 8) == 0xFFFFFFFF && c.beam_vis < 0, "cerb: the beam off removes its row");
  }
  RUN(sub_87913798, C);
  CHECK(cerbs::S().cerbs[C].hit && g_native[0x87913798] == 1, "cerb: a hit callback wakes it and runs Legion's");
  RUN(sub_87913810, C);
  CHECK((Read(B, C + 0x44C4) & 0x1FF) == 0x1FF && cerbs::S().cerbs[C].dead && g_native[0x87913810] == 1,
        "cerb: slot 32 marks Legion's corpses broken and runs Legion's death");
  clear_requests(C);
  RUN(sub_87912548, C);
  CHECK(g_native[0x87912548] == 1 && B[LAYERS + 0x29] == 1 && cerbs::S().cerbs[C].death_t == 1,
        "cerb: dead, Legion's update runs and CotM's death starts");
  {   // the explosions keep coming the whole death (the removed rows' cooldown counts down here too)
    const auto& c = cerbs::S().cerbs[C];
    bool fresh = true;
    while (c.death_t < cerbs::kDeathBooms - 4) {
      RUN(sub_87912548, C);
      if (c.death_t % 4 == 1 && c.death_t > 4) {   // just after a burst tick: a boom of age 0 or 1 is there
        bool any = false;
        for (const auto& b : c.booms) any |= b.second <= 1;
        fresh &= any;
      }
    }
    CHECK(fresh && !c.booms.empty(), "cerb: death explosions keep spawning until tick 420, not only the first ~2 s");
    clear_requests(C);
  }
  {   // placed at a floating boss's height (Legion's, 120 px up): he starts on the floor below, wakes and acts
    constexpr uint32_t C2 = 0x40280000;
    g_floor_y = 500;
    RUN(sub_87911B08, C2);
    Float(B, C2 + 0xA4, 1000), Float(B, C2 + 0xA8, 380), Float(B, C2 + 0x9C, 1050), Float(B, C2 + 0xA0, 499);
    RUN(sub_87912548, C2);
    const auto& c2 = cerbs::S().cerbs[C2];
    CHECK(c2.floor == 499 && c2.y == 499 && std::fabs(Float(B, C2 + 0xB0) - 119 * 60) < 1,
          "cerb: placed above the ground, the floor below is his (and the exe moves him there)");
    Float(B, C2 + 0xA8, 499);
    for (int k = 0; k < 40; ++k) RUN(sub_87912548, C2);
    CHECK(cerbs::S().cerbs[C2].awake && cerbs::S().cerbs[C2].mode == cerbs::kWalkLoop,
          "cerb: on that floor, the player near wakes him and he walks");
    constexpr uint32_t C3 = 0x402C0000;
    RUN(sub_87911B08, C3);
    Float(B, C3 + 0xA4, 1000), Float(B, C3 + 0xA8, 500), Float(B, C3 + 0x9C, 3000), Float(B, C3 + 0xA0, 500);
    int logs = g_test_logs;
    RUN(sub_87912548, C3);
    CHECK(cerbs::S().cerbs[C3].floor == 500, "cerb: placed on the ground, his floor is the placement's y");
#ifndef COTM_VERBOSE
    CHECK(g_test_logs == logs, "cerb: on the ground: no note");
#endif
    g_floor_y = 1 << 30;
    constexpr uint32_t C4 = 0x402E0000;
    RUN(sub_87911B08, C4);
    Float(B, C4 + 0xA4, 1000), Float(B, C4 + 0xA8, 300), Float(B, C4 + 0x9C, 3000), Float(B, C4 + 0xA0, 300);
    logs = g_test_logs;
    RUN(sub_87912548, C4);
    CHECK(cerbs::S().cerbs[C4].floor == 300, "cerb: no floor below at all: the placement's y");
#ifndef COTM_VERBOSE
    CHECK(g_test_logs == logs + 1, "cerb: no floor below: one note line, also without COTM_VERBOSE");
    logs = g_test_logs;
    for (int k = 0; k < 5; ++k) RUN(sub_87912548, C4);
    CHECK(g_test_logs == logs, "cerb: ... once per Cerberus, not every update");
#endif
    g_floor_y = 500;   // (as the sections below had it)
  }

  // ---- puppet shots (Cerberus's and the bomber's)
  constexpr uint32_t P = 0x40300000, PSPR = 0x40308000, ROWS = 0x40310000;
  Put(B, P + 0x258, PSPR), Put(B, P + 0x21C, ROWS | 2);
  const uint32_t row2 = ROWS + 2 * 32;
  Float(B, row2, 300), Float(B, row2 + 4, 200), Put(B, row2 + 8, 21), Put(B, row2 + 12, 1);
  Float(B, row2 + 16, 0.5f), Float(B, row2 + 20, 6.25f), Float(B, row2 + 24, 1.0f);
  RUN(sub_87A11AB8, P);
  CHECK(Read(B, PSPR) == 21 && Read(B, PSPR + 0x30) == 2 && Float(B, PSPR + 0x50) == 0.5f && Float(B, PSPR + 0x38) == 6.25f,
        "puppet: setup takes its row (animation, mirror, rotation, scale)");
  Float(B, P + 0x5C, 290), Float(B, P + 0x60, 200);
  RUN(sub_87A11D40, P);
  CHECK(std::fabs(Float(B, P + 0x64) - 600) < 0.01f && g_native[0x87A11D40] == 0, "puppet: follows its row by velocity");
  Put(B, row2 + 8, 0xFFFFFFFF);
  RUN(sub_87A11D40, P);
  CHECK(Read(B, P + 0x324) == 4 && g_native[0x87A11D40] == 1, "puppet: a removed row ends it through the body's update");
  RUN(sub_87A11D40, P);
  CHECK(g_native[0x87A11D40] == 2, "puppet: an unknown shot is Legion's body");
  Put(B, P + 0x21C, 0);
  RUN(sub_87E11AB8, P);
  RUN(sub_87E11D40, P);
  CHECK(g_native[0x87E11AB8] == 1 && g_native[0x87E11D40] == 1, "puppet: the bomber's module, a shot with no row: the body's own");

  // ---- the orb spell (Charlotte's Lightning Orb)
  constexpr uint32_t O = 0x40400000, OW = 0x40410000;
  for (int k = 0; k < 61; ++k) RUN(sub_87C11D38, O);
  CHECK(g_native[0x87C11D38] == 1, "orb: never linked to its wrapper: after 60 frames the template ends it");
  link_shot(5, OW, O, 0x00010009);
  Float(B, O + 0x5C, 400), Float(B, O + 0x60, 300), Float(B, O + 0x324, 1.0f), B[O + 0x204] = 2;
  RUN(sub_87C11D38, O);
  {
    auto& s = cotm_orb::S().shots[O];
    CHECK(s.phase == 0 && Float(B, O + 0x5C) == 416 && s.rain == 110 && s.y == 254, "orb: a cast starts at the hand and rises");
  }
  for (int k = 0; k < 19; ++k) RUN(sub_87C11D38, O);
  CHECK(cotm_orb::S().shots[O].phase == 1 && cotm_orb::S().shots[O].risen == 112, "orb: stops at the set height");
  for (int k = 0; k < 20; ++k) RUN(sub_87C11D38, O);
  CHECK(g_factory_calls >= 1 && g_factory_kind == 8 && g_factory_id == 26 && g_factory_owner == 0x00010009,
        "orb: rains bolt pieces from the skill factory as the caster's Lightning Orb shots");
  // an enemy's shot of the same module follows Cerberus's row
  constexpr uint32_t E = 0x40420000, EW = 0x40430000;
  link_shot(6, EW, E, 0x00010010, 0x10);
  Put(B, EW + 0x170, ROWS | 3);
  Float(B, ROWS + 96, 10), Float(B, ROWS + 100, 20), Put(B, ROWS + 104, 13), Put(B, ROWS + 108, 0);
  RUN(sub_87C11D38, E);
  CHECK(cotm_orb::S().shots[E].row == ROWS + 96 && cotm_orb::S().shots[E].x == 10, "orb: Cerberus's own orb follows his row");

  // ---- Skeleton Bomber
  constexpr uint32_t SB = 0x40500000, SBSPR = 0x40508000;
  g_factory_object = SB;
  RUN(sub_87D113F0, 0);
  RUN(sub_87D117E0, SB);
  CHECK(count_id(SB, 0xB, 0x4007) == 1, "bomber: one preload request for shot (11, 0x4007)");
  clear_requests(SB);
  Put(B, SB + 0x2B8, SBSPR);
  RUN(sub_87D115A0, SB);
  CHECK(B[SB + 0x229] == 1 && Read(B, SB + 0x44A0) == 0x24012 && Float(B, SB + 0x250) == 8.0f && B[SBSPR + 0x66] == 1,
        "bomber: setup gives the 8-bit Skeleton's gravity and floor collision");
  g_floor_y = 1 << 30;
  Float(B, SB + 0xA4, 500), Float(B, SB + 0xA8, 400), Float(B, SB + 0x9C, 1000), Float(B, SB + 0xA0, 400);
  Put(B, SB + 0x258, 1);
  RUN(sub_87D117E8, SB);
  CHECK(std::fabs(Float(B, SB + 0xAC)) == 15.0f && Read(B, SBSPR) == sbomb::kAnimWalk, "bomber: walks at 15 px/s");
  Float(B, SB + 0x9C, 560);
  for (int k = 0; k < 400 && count_id(SB, 0xB, 0x4007) == 0; ++k) RUN(sub_87D117E8, SB);
  {
    const auto rs = requests(SB);
    CHECK(rs.size() == 1 && Read(B, rs[0] + 0x28) == 0x4000010A && Read(B, rs[0] + 0x18) == (sbomb::S().bombers[SB].table | 0) &&
          Float(B, rs[0] + 0x00) == 514 && Float(B, rs[0] + 0x04) == 376,
          "bomber: throws a fire bomb 14 px ahead, 24 up from its feet (its position: no 8 px drop)");
    CHECK(sbomb::S().bombers[SB].dir == 1, "bomber: turned to the player to throw");
  }
  {
    const uint32_t row0 = sbomb::S().bombers[SB].table + 8;
    CHECK(Read(B, row0) == sbomb::kShotBomb, "bomber: the bomb's row shows the bomb");
    g_solid_x = 530;
    for (int k = 0; k < 40 && Read(B, row0) == sbomb::kShotBomb; ++k) RUN(sub_87D117E8, SB);
    CHECK(Read(B, row0) == sbomb::kShotBlast, "bomber: the bomb explodes on a wall");
    for (int k = 0; k < 50; ++k) RUN(sub_87D117E8, SB);
    CHECK(Read(B, row0) == 0xFFFFFFFF, "bomber: the explosion's row is removed after 48 ticks");
    g_solid_x = 1 << 30;
  }
  // a second bomb explodes just before the bomber dies: its death (32 ticks) is shorter than the explosion (48)
  constexpr uint32_t BP = 0x40520000, BPSPR = 0x40528000;
  const uint32_t row0 = sbomb::S().bombers[SB].table + 8;
  clear_requests(SB);
  for (int k = 0; k < 400 && count_id(SB, 0xB, 0x4007) == 0; ++k) RUN(sub_87D117E8, SB);
  CHECK(count_id(SB, 0xB, 0x4007) == 1 && Read(B, row0) == sbomb::kShotBomb, "bomber: throws a second bomb on the same row");
  Put(B, BP + 0x258, BPSPR), Put(B, BP + 0x21C, sbomb::S().bombers[SB].table | 0);
  RUN(sub_87E11AB8, BP);                               // its puppet shot takes the row
  g_solid_x = 530;
  for (int k = 0; k < 40 && Read(B, row0) == sbomb::kShotBomb; ++k) RUN(sub_87D117E8, SB);
  CHECK(Read(B, row0) == sbomb::kShotBlast, "bomber: the second bomb explodes");
  g_solid_x = 1 << 30;
  RUN(sub_87E11D40, BP);
  CHECK(Read(B, BPSPR) == sbomb::kShotBlast && Read(B, BP + 0x324) != 4, "bomber: its shot shows the explosion");
  B[SB + 0x44D3] = 1;
  for (int k = 0; k < 31; ++k) RUN(sub_87D117E8, SB);
  CHECK(g_native[0x87D117E8] == 1 && Read(B, SBSPR) == sbomb::kAnimDeath && B[SB + 0x229] == 0, "bomber: its death scatters the bones first");
  CHECK(Read(B, row0) == sbomb::kShotBlast, "bomber: the explosion goes on while the bones scatter");
  RUN(sub_87D117E8, SB);
  CHECK(g_native[0x87D117E8] == 2 && !sbomb::S().bombers.count(SB), "bomber: then the Bat's own death");
  CHECK(Read(B, row0) == 0xFFFFFFFF, "bomber: its death removes an explosion still on screen");
  {
    const int shot_native = g_native[0x87E11D40];
    RUN(sub_87E11D40, BP);
    CHECK(Read(B, BP + 0x324) == 4 && g_native[0x87E11D40] == shot_native + 1,
          "bomber: the explosion's shot ends through the body's update");
  }
  Put(B, SBSPR, 0x77);
  RUN(sub_87D117E8, SB);
  CHECK(g_native[0x87D117E8] == 3 && !sbomb::S().bombers.count(SB) && Read(B, SBSPR) == 0x77,
        "bomber: the death runs once (later frames are the Bat's own)");

  // ---- the bomber's soul: slot 16
  constexpr uint32_t BS = 0x40600000, BW = 0x40610000;
  RUN(sub_87F12038, BS);
  CHECK(g_native[0x87F12038] == 1, "bomb soul: slot 16 on an unknown shot is the template's");
  link_shot(7, BW, BS, 0x0001000A);
  Float(B, BS + 0x324, 1.0f);
  RUN(sub_87F11D38, BS);
  RUN(sub_87F12038, BS);
  CHECK(g_native[0x87F12038] == 1 && sbomb_soul::B().bombs[BS].hit, "bomb soul: slot 16 on a flying bomb makes it explode");
  RUN(sub_87F11D38, BS);
  CHECK(sbomb_soul::B().bombs[BS].blast, "bomb soul: it explodes");
  for (int k = 0; k < 60; ++k) RUN(sub_87F11D38, BS);
  CHECK(sbomb_soul::B().bombs[BS].ended && g_native[0x87F11D38] >= 1, "bomb soul: after 48 ticks the template ends it");

  // ---- the recursive lock
  {
    cotm::Lock l;
    l.lock(); l.lock(); l.unlock(); l.unlock();
    CHECK(true, "lock: recursive on one thread");
  }
  std::printf("%d passed, %d failed\n", g_pass, g_fail);
  return g_fail ? 1 : 0;
}
