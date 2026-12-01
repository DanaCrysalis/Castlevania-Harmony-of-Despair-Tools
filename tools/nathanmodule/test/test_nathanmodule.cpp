// Host test of Nathan's module code (tools/nathanmodule/src): nathan_module.cpp compiled against the SDK's headers with
// fake game functions, on a fake guest memory (4 GB reserved, pages committed on first touch). It checks the port's
// changes to Dana's code: the replay flag in the player block (no thread_local), Alive = HP > 0, X4 (RefreshWhip's own
// capture of the whip hit's flags and damage), C2 (targets from the entity table), healing through 8244E268, X1 (the
// colliders' methods are the module's stubs; other colliders reach the exe's), X5 (Pluto + Manticore's refund after
// the native update) and K1 (the allocation resets the tail and writes the vtable).
// Run by test_nathanmodule.py (it compiles this with the module's own compiler flags).
#define NATHAN_MODULE_HEADER "fake_init.h"
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <unordered_map>
#include <vector>
#include <algorithm>
#include <string>
#include "../src/nathan_module.cpp"

using namespace harmony::nathan;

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
static std::vector<uint32_t> g_calls;
static void noop(PPCContext&, uint8_t*) {}
namespace rex::runtime {
PPCFunc* ResolveIndirectFunction(uint32_t a) {
  g_calls.push_back(a);
  auto it = g_fn.find(a);
  return it == g_fn.end() ? &noop : it->second;
}
}
static bool called(uint32_t a) { for (auto c : g_calls) if (c == a) return true; return false; }

// the module's own generated functions, as fakes
static float g_spend;   // MP the native player update spends
extern "C" {
static float g_tackle;  // MP a Tackle pays inside it (BeginTackle's record at kTackle + 20 = 7700)
REX_FUNC(__imp__sub_836D1FC8) {
  const auto st = Read(base, ctx.r3.u32 + 88);
  if (st) Float(base, st + 8, Float(base, st + 8) - g_spend - g_tackle);
  if (g_tackle) Float(base, ctx.r3.u32 + 7700, Float(base, ctx.r3.u32 + 7700) + g_tackle);
}
static int g_start_ok; static float g_start_cost;   // the command starter's answer and the MP it pays
REX_FUNC(__imp__sub_836DD610) {
  const auto st = Read(base, Read(base, ctx.r3.u32 + 4) + 88);
  if (g_start_ok && st) Float(base, st + 8, Float(base, st + 8) - g_start_cost);
  ctx.r3.u64 = g_start_ok;
}
REX_FUNC(__imp__sub_836D0000) {}
REX_FUNC(__imp__sub_836D00F8) {}
REX_FUNC(__imp__sub_836D11B8) {}
REX_FUNC(__imp__sub_836D1358) {}
REX_FUNC(__imp__sub_836D1378) {}
REX_FUNC(__imp__sub_836D16C8) {}
REX_FUNC(__imp__sub_836D17A8) {}
REX_FUNC(__imp__sub_836D18B8) {}
REX_FUNC(__imp__sub_836D1948) {}
REX_FUNC(__imp__sub_836D3670) {}
REX_FUNC(__imp__sub_836D36B8) {}
REX_FUNC(__imp__sub_836D3790) {}
REX_FUNC(__imp__sub_836D4638) {}
REX_FUNC(__imp__sub_836D7C50) {}
REX_FUNC(__imp__sub_836DBEF8) {}
REX_FUNC(__imp__sub_836DC9A0) {}
REX_FUNC(__imp__sub_836EC160) {}
REX_FUNC(__imp__sub_836EC170) {}
REX_FUNC(sub_836DC760) {}
REX_FUNC(sub_836DC8B0) {}
}

static uint32_t g_heal_owner; static double g_heal_amount;
static void fake_recover(PPCContext& c, uint8_t* b) {   // 8244E268: owner r3, f1 amount
  g_heal_owner = c.r3.u32, g_heal_amount = c.f1.f64;
  const auto p = Read(b, c.r3.u32 + 0x924), st = Read(b, p + 88);
  Float(b, st + 4, Float(b, st + 4) + float(c.f1.f64));
}
static std::vector<std::string> g_cues;   // cue names given to the game's sound helper 82239218
static void fake_sound(PPCContext& c, uint8_t* b) { g_cues.emplace_back(reinterpret_cast<const char*>(b + c.r3.u32)); }
static bool cue(const char* name) { return std::find(g_cues.begin(), g_cues.end(), name) != g_cues.end(); }
static int g_slope = 2;   // (past x 400 the floor rises 1 px per g_slope px: 2 = a half slope, 1 = 45 degrees)
static int floor_at(int x) { return x > 400 ? 1184 - (x - 400) / g_slope : 1184; }
static void fake_floor(PPCContext& c, uint8_t*) {
  const int x = int32_t(c.r3.u32), y = int32_t(c.r4.u32);
  c.r3.u64 = y >= floor_at(x) ? uint32_t(-(y - floor_at(x) + 1)) : 0;
}
static void fake_water(PPCContext& c, uint8_t*) { c.r3.u64 = 0; }   // (823C2340: dry everywhere)
static void fake_wall(PPCContext& c, uint8_t*) { c.r3.u64 = int32_t(c.r3.u32) < 100 ? 1 : 0; }   // (a wall left of x 100)
static int g_native_attack, g_native_prepare;
static void fake_attack(PPCContext&, uint8_t*) { ++g_native_attack; }
static void fake_prepare(PPCContext&, uint8_t*) { ++g_native_prepare; }
static constexpr uint32_t COLL = 0x40070000;
static void fake_collider_alloc(PPCContext& c, uint8_t*) { c.r3.u64 = COLL; }
static constexpr uint32_t ALLOCATED = 0x40100000;
static void fake_player_alloc(PPCContext& c, uint8_t*) { c.r3.u64 = c.r3.u32 == kSize ? ALLOCATED : 0; }

// ---- a Nathan in guest memory
static constexpr uint32_t PLAYER = 0x40010000, OWNER = 0x40020000, STATS = 0x40030000, EQUIP = 0x40031000,
                          MGR = 0x40040000, TABLE = 0x40050000, WEAPON = 0x40060000, LIST = 0x40060800,
                          HIT = 0x40061000, HIT2 = 0x40062000;
static uint32_t handle_of(unsigned index) { return 0x00010000u | index; }
static void put_entity(unsigned index, uint32_t object) {
  Write(B, TABLE + index * 16, handle_of(index)), Write(B, TABLE + index * 16 + 4, object);
  if (TABLE + (index + 1) * 16 > Read(B, MGR + 0xB0)) Write(B, MGR + 0xB0, TABLE + (index + 1) * 16);
}
static void make_nathan(uint32_t card, uint32_t attribute) {
  Write(B, PLAYER, kVtable);
  Write(B, PLAYER + 88, STATS);
  Write(B, PLAYER + kOriginalSize + 8, OWNER + 0x74);   // (the motion table callback's owner + 0x74)
  Write(B, OWNER + 8, 2), Write(B, OWNER + 0x924, PLAYER), Write(B, OWNER + 0x930, 1), Write(B, OWNER + 0x9C8, EQUIP);
  Write(B, EQUIP, kWhip), Write(B, EQUIP + 48, card), Write(B, EQUIP + 52, kSalamander + attribute);
  Float(B, STATS + 4, 50), Float(B, STATS + 8, 50), Float(B, STATS + 16, 100), Float(B, STATS + 28, 0);
  Float(B, PLAYER + kPairLevel, 1), Float(B, PLAYER + 564, 1.0f / 60);
  Write(B, 0x8291D9F0, MGR), Write(B, MGR + 0xAC, TABLE), Write(B, MGR + 0xB0, TABLE);
}

// (the state's motion table word is the owner + 0x74 the module finds the owner by)
static void save(DssState s) { s.motion_table = OWNER + 0x74; Save(B, PLAYER, s); }

int main() {
  B = (uint8_t*)VirtualAlloc(nullptr, 1ull << 32, MEM_RESERVE, PAGE_READWRITE);
  if (!B) return std::printf("no guest memory\n"), 2;
  AddVectoredExceptionHandler(1, commit_on_touch);
  g_fn[0x8244E268] = &fake_recover;
  g_fn[0x82239218] = &fake_sound;
  g_fn[0x823C2D80] = &fake_floor, g_fn[0x823C2468] = &fake_wall, g_fn[0x823C2720] = &fake_wall, g_fn[0x823C2340] = &fake_water;
  g_fn[kNativeAttack] = &fake_attack, g_fn[kNativePrepare] = &fake_prepare;
  g_fn[0x825FC4B0] = &fake_collider_alloc;
  PPCContext ctx{};
  ctx.r1.u64 = 0x50000000;

  // ---- the replay flag lives in the player block
  make_nathan(kMercury, 0);
  CHECK(!Replaying(B, PLAYER), "not replaying at first");
  {
    const ReplayScope a(B, PLAYER, true);
    CHECK(Replaying(B, PLAYER) && Read(B, PLAYER + kReplaying) == 1, "a replay scope sets the player's flag");
    {
      const ReplayScope inner(B, PLAYER, false);
      CHECK(Replaying(B, PLAYER), "a nested scope keeps the outer replay");
      ResetProjectiles(B, PLAYER);
      CHECK(Replaying(B, PLAYER), "ResetProjectiles inside a replay keeps the flag (the tail is outside its clear)");
    }
    CHECK(Replaying(B, PLAYER), "still replaying after the nested scope");
  }
  CHECK(!Replaying(B, PLAYER), "the flag is put back after the scope");
  { const ReplayScope none(B, 0, true); CHECK(!Replaying(B, 0), "no player: no flag, nothing written"); }
  {
    const ReplayScope a(B, PLAYER, false);
    CHECK(!Replaying(B, PLAYER), "a scope for the local player does not replay");
  }

  // ---- Alive: HP > 0 (stats +308 is not death)
  Write(B, STATS + 308, 1);
  CHECK(Alive(B, PLAYER), "alive with HP and stats+308 set (Dana's extra test dropped)");
  Float(B, STATS + 4, 0);
  CHECK(!Alive(B, PLAYER), "HP 0: not alive");
  Float(B, STATS + 4, 50), Write(B, STATS + 308, 0);

  // ---- X4: RefreshWhip captures the native flags and damage itself
  put_entity(3, WEAPON);
  Write(B, EQUIP + 0x50, handle_of(3));
  Write(B, WEAPON + 0x88, 0x91), Write(B, WEAPON + 0x8C, 1), Write(B, WEAPON + 60, LIST), Write(B, WEAPON + 64, LIST + 4);
  Write(B, LIST, HIT);
  Write(B, HIT + 176, 0x40000001), Float(B, HIT + 0x110, 100);
  DssState s;
  s.Select(6, kActionMercury);   // (Mercury + Griffin: element 0, the held scale .63)
  s.enabled = 1, s.paid_swing = 1, s.hold_time = 0;
  Write(B, EQUIP + 52, kSalamander + 6);
  save(s);
  RefreshWhip(B, PLAYER);
  CHECK(Read(B, PLAYER + 1024) == 0x40000001 && Float(B, PLAYER + 1028) == 100, "a new hit: its native flags and damage taken");
  CHECK(Float(B, HIT + 0x110) == 100, "no hold: damage unscaled");
  s.hold_time = .5f; save(s);
  RefreshWhip(B, PLAYER);
  CHECK(Float(B, HIT + 0x110) == 63, "held (Griffin): 63 % of the native damage");
  RefreshWhip(B, PLAYER);
  CHECK(Float(B, HIT + 0x110) == 63 && Float(B, PLAYER + 1028) == 100, "again: still 63 % of the native 100, not compounded");
  Float(B, HIT + 0x110, 200);
  RefreshWhip(B, PLAYER);
  CHECK(Float(B, PLAYER + 1028) == 200 && Float(B, HIT + 0x110) == 126, "the game rewrote the damage: the new native value taken");
  // the element on the flags (Mercury + Salamander: fire 0x100)
  s.Select(0, kActionMercury); s.enabled = 1, s.paid_swing = 1, s.hold_time = 0;
  Write(B, EQUIP + 52, kSalamander + 0);
  save(s);
  RefreshWhip(B, PLAYER);
  CHECK(Read(B, HIT + 176) == 0x40000101, "Mercury + Salamander: fire added to the native flags");
  RefreshWhip(B, PLAYER);
  CHECK(Read(B, PLAYER + 1024) == 0x40000001, "the written flags are not taken as native ones");
  s.Disable(false); save(s);
  RefreshWhip(B, PLAYER);
  CHECK(Read(B, HIT + 176) == 0x40000001 && Float(B, HIT + 0x110) == 200, "DSS off: the native flags and damage back");
  Write(B, LIST, HIT2), Write(B, HIT2 + 176, 0x40000004), Float(B, HIT2 + 0x110, 77);
  RefreshWhip(B, PLAYER);
  CHECK(Read(B, PLAYER + 1024) == 0x40000004 && Float(B, PLAYER + 1028) == 77 && Read(B, PLAYER + kWhipHit) == HIT2,
        "another hit object: its own values taken");
  Write(B, LIST, HIT);

  // ---- C2: DSS targets from the entity table
  constexpr uint32_t E1 = 0x40080000, E2 = 0x40080400, E3 = 0x40080800, E4 = 0x40080C00;
  put_entity(10, E1), Write(B, E1 + 8, 4), Float(B, E1 + 0x58, 100), Float(B, E1 + 0x5C, 200);
  put_entity(11, E2), Write(B, E2 + 8, 4), B[E2 + 23] = 1, Float(B, E2 + 0x58, 10), Float(B, E2 + 0x5C, 10);
  put_entity(12, E3), Write(B, E3 + 8, 2), Float(B, E3 + 64, 1), Float(B, E3 + 68, 1);
  put_entity(13, E4), Write(B, E4 + 8, 4), Float(B, E4 + 0x58, 300), Float(B, E4 + 0x5C, 300);
  auto t = FindDssTarget(B, PLAYER, 0, 0);
  CHECK(t.handle == handle_of(10) && t.x == 100 && t.y == 180, "the nearest live enemy (dead ones and players skipped), lifted 20 px");
  t = FindDssTarget(B, PLAYER, 250, 250, handle_of(13));
  CHECK(t.handle == handle_of(13) && t.x == 300 && t.y == 280, "a wanted enemy");
  t = FindDssTarget(B, PLAYER, 0, 0, handle_of(11));
  CHECK(!t.handle, "a wanted dead enemy: none");
  constexpr uint32_t E5 = 0x40081000;   // (an enemy with nothing at +0x58: the +0x40 fallback)
  put_entity(14, E5), Write(B, E5 + 8, 4), Float(B, E5 + 0x40, 500), Float(B, E5 + 0x44, 520);
  t = FindDssTarget(B, PLAYER, 500, 500);
  CHECK(t.handle == handle_of(14) && t.x == 500 && t.y == 500, "nothing at +0x58: the position at +0x40");
  t = FindDssTarget(B, PLAYER, 1000, 1000);
  CHECK(!t.handle, "nothing within 400 px: none");
  Write(B, MGR + 0xB0, TABLE - 16);
  CHECK(!FindDssTarget(B, PLAYER, 0, 0).handle, "a bad table: none");
  Write(B, MGR + 0xB0, TABLE + 15 * 16);

  // ---- healing through the game's recovery 8244E268
  Float(B, STATS + 4, 50);
  g_heal_owner = 0; float got = SummonHeal(ctx, B, PLAYER, 10);
  CHECK(g_heal_owner == OWNER && g_heal_amount == 10 && got == 10 && Float(B, STATS + 4) == 60, "a heal: 8244E268 (owner, 10)");
  Float(B, STATS + 4, 95.5f);
  got = SummonHeal(ctx, B, PLAYER, 10);
  CHECK(g_heal_amount == 5 && got > 4 && got < 6, "near full: at most the room left, whole HP");
  Float(B, STATS + 4, 100); g_heal_owner = 0;
  CHECK(SummonHeal(ctx, B, PLAYER, 10) == 0 && !g_heal_owner, "full HP: no recovery");
  Float(B, STATS + 4, 50);
  { const ReplayScope r(B, PLAYER, true); CHECK(SummonHeal(ctx, B, PLAYER, 10) == 0 && !g_heal_owner, "a copy (replaying): no heal"); }
  Float(B, PLAYER + kPairLevel, 9);
  SummonHeal(ctx, B, PLAYER, 10);
  CHECK(g_heal_amount == 20, "pair level 9: healing x2");
  Float(B, PLAYER + kPairLevel, 1);

  // ---- X1: the colliders' methods
  Write(B, 0x828F57A4, 0x40090000);
  uint32_t hit = NativeHit(ctx, B, PLAYER, 10, 20, 4, 4, 5, 0, 0, 0);
  CHECK(hit == COLL && Read(B, COLL) == COLL + kSummonColliderTable &&
        Read(B, COLL + kSummonColliderTable + 0x1C) == kStubAttack, "a DSS collider: its attack method is the module's stub");
  SummonParticle part{}; part.id = 3, part.left = -2, part.top = -2, part.right = 2, part.bottom = 2;
  DssState us; us.Select(1, kActionUranus);
  SummonParticleHit(ctx, B, PLAYER, us, part);
  CHECK(Read(B, COLL + kSummonColliderTable + 0x1C) == kStubPrepare && Read(B, COLL + kSummonColliderTable + 0x24) == kStubAttack,
        "a summon particle: prepare and attack are the module's stubs");
  constexpr uint32_t OTHER = 0x400A0000;
  ctx.r3.u64 = OTHER; g_native_attack = 0;
  sub_836EC170(ctx, B);
  CHECK(g_native_attack == 1, "the attack stub: another collider goes to the exe's 824827F0");
  g_native_prepare = 0;
  sub_836EC160(ctx, B);
  CHECK(g_native_prepare == 1, "the prepare stub: another collider goes to the exe's 824823A0");
  // a DSS collider whose owner is not Nathan is ended
  constexpr uint32_t STRANGER = 0x400B0000, SP = 0x400B4000;
  put_entity(20, STRANGER), Write(B, STRANGER + 8, 2), Write(B, STRANGER + 0x924, SP), Write(B, SP, 0x12345678);
  Write(B, COLL + 0xA4, handle_of(20)), Write(B, COLL + 0x190, kProjTag), B[COLL + 0x17] = 0;
  ctx.r3.u64 = COLL; g_native_attack = 0;
  sub_836EC170(ctx, B);
  CHECK(B[COLL + 0x17] == 1 && !g_native_attack, "a DSS collider of someone else: ended, the exe's method not called");
  // Nathan's pooled shot past its life is ended without a submit
  put_entity(21, OWNER);
  Write(B, COLL + 0xA4, handle_of(21)), B[COLL + 0x17] = 0, Write(B, COLL + 0x194, 99), Float(B, COLL + 0x188, .2f);
  ctx.f1.f64 = 1.0 / 60; g_calls.clear();
  sub_836EC170(ctx, B);
  CHECK(B[COLL + 0x17] == 1 && !called(0x82484180), "Nathan's shot past .12 s: ended, not submitted");
  Float(B, COLL + 0x188, 0), B[COLL + 0x17] = 0, Write(B, COLL + 0x18C, 0), Write(B, COLL + 0xAC, 0xFFFFFFFFu);
  g_calls.clear();
  sub_836EC170(ctx, B);
  CHECK(!B[COLL + 0x17] && called(0x82484180) && Read(B, COLL + 0x18C) == 1, "Nathan's fresh shot: submitted once (82484180)");
  g_calls.clear();
  sub_836EC170(ctx, B);
  CHECK(!called(0x82484180), "and not again");

  // ---- X5: Pluto + Manticore refunds half of what the native update spent
  make_nathan(0x6E1, 5);
  DssState pl; pl.Select(5, kActionPluto); pl.enabled = 1; save(pl);
  Float(B, STATS + 8, 50); g_spend = 5;
  ctx.r3.u64 = PLAYER;
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 47, "Pluto + Manticore: a 5 MP throw costs 3 (Dana's (cost+1)/2)");
  CHECK(!Replaying(B, PLAYER), "the local update leaves no replay flag");
  g_spend = 0; Float(B, STATS + 8, 50);
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 50, "nothing spent: nothing refunded");
  Float(B, STATS + 8, 37);   // (a throw spent outside the native update, after the mark at 50)
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 43, "Pluto + Manticore: 13 MP spent between updates, 6 refunded at the next");
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 43, "and only once");
  Float(B, STATS + 8, 33), Float(B, PLAYER + kTacklePaid, 10);   // (a Tackle's 10 MP, paid after the mark at 43)
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 33 && Float(B, PLAYER + kTacklePaid) == 0, "Pluto + Manticore: a Tackle between updates: full price");
  static_assert(kTacklePaid == 7700);
  {   // the Tackle is paid once: by the command starter (836DD610, wrapped to record it), never again by BeginTackle
    constexpr uint32_t TSTATE = 0x40065000, SSTATE = 0x40066000;
    Write(B, TSTATE + 4, PLAYER), Write(B, TSTATE + 8, 0), Write(B, SSTATE + 4, PLAYER);
    Write(B, PLAYER + 0x16C, kTackleArt), Float(B, PLAYER + 0x178, 7), Float(B, STATS + 8, 50), Float(B, PLAYER + kTacklePaid, 0);
    const auto r3 = ctx.r3.u64;   // (the updates below run with the player in r3)
    g_start_ok = 1, g_start_cost = 7;
    ctx.r3.u64 = SSTATE; sub_836DD610(ctx, B);
    CHECK(ctx.r3.u8 == 1 && Float(B, STATS + 8) == 43 && Float(B, PLAYER + kTacklePaid) == 7,
          "the starter's 7 MP for the Tackle row is recorded for the MP windows");
    Float(B, PLAYER + kTacklePaid, 0), g_start_ok = 0, g_start_cost = 0;
    ctx.r3.u64 = SSTATE; sub_836DD610(ctx, B);
    CHECK(ctx.r3.u8 == 0 && Float(B, STATS + 8) == 43 && Float(B, PLAYER + kTacklePaid) == 0,
          "a request the starter refuses (too little MP): nothing recorded");
    Write(B, PLAYER + 0x16C, kTackleArt + 1), g_start_ok = 1, g_start_cost = 5;
    ctx.r3.u64 = SSTATE; sub_836DD610(ctx, B);
    CHECK(Float(B, STATS + 8) == 38 && Float(B, PLAYER + kTacklePaid) == 0, "another row's start: not the Tackle's");
    g_start_ok = 0, g_start_cost = 0, Write(B, PLAYER + 0x16C, kTackleArt), ctx.r3.u64 = r3;
    Float(B, STATS + 8, 50);
    BeginTackle(ctx, B, TSTATE);
    CHECK(Float(B, STATS + 8) == 50 && Float(B, PLAYER + kTacklePaid) == 0 && Read(B, PLAYER + kTackle) == 1,
          "BeginTackle: the row's cost was paid by the starter: nothing paid again, the dash starts");
    Write(B, PLAYER + kTackle, 0), Float(B, STATS + 8, 3);   // (7 already paid out of 10)
    BeginTackle(ctx, B, TSTATE);
    CHECK(Float(B, STATS + 8) == 3 && Read(B, PLAYER + kTackle) == 1,
          "BeginTackle: MP left below the cost after the starter paid: still dashes (the reported bug)");
    Write(B, PLAYER + kTackle, 0), Float(B, PLAYER + 0x178, 0), Float(B, STATS + 8, 50);
    BeginTackle(ctx, B, TSTATE);
    CHECK(Float(B, STATS + 8) == 50 - kTackleMp && Float(B, PLAYER + kTacklePaid) == kTackleMp && Read(B, PLAYER + kTackle) == 1,
          "BeginTackle: a row without a cost pays the balance's MP and records it");
    Write(B, PLAYER + kTackle, 0), Float(B, PLAYER + kTacklePaid, 0), Float(B, STATS + 8, kTackleMp / 2);
    BeginTackle(ctx, B, TSTATE);
    CHECK(Float(B, STATS + 8) == kTackleMp / 2 && Float(B, PLAYER + kTacklePaid) == 0 && Read(B, PLAYER + kTackle) == 2,
          "BeginTackle: a row without a cost and too little MP: refused, nothing recorded");
    Write(B, PLAYER + kTackle, 0), Write(B, PLAYER + kTackle + 4, 0), Write(B, PLAYER + 0x16C, 0), Float(B, PLAYER + 0x178, 0);
    Float(B, STATS + 8, 33);   // (as the last update marked it)
  }
  g_spend = 5, g_tackle = 2;                                   // (inside one update: a 5 MP throw and a 2 MP Tackle)
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 28, "Pluto + Manticore: a throw and a Tackle in one update: only the throw halved");
  g_spend = 0, g_tackle = 0;
  make_nathan(0x6E1, 4);
  pl.Select(4, kActionPluto); pl.enabled = 1; save(pl);
  Float(B, STATS + 8, 50); g_spend = 5;
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) < 45.01f && Float(B, STATS + 8) > 44, "another Pluto pair: the full cost (and its drain)");
  Write(B, OWNER + 0x930, 2);   // (a copy of another machine's Nathan)
  make_nathan(0x6E1, 5); Write(B, OWNER + 0x930, 2);
  pl.Select(5, kActionPluto); pl.enabled = 1; save(pl);
  Float(B, STATS + 8, 50); g_spend = 5;
  sub_836D1FC8(ctx, B);
  CHECK(Float(B, STATS + 8) == 45 && !Replaying(B, PLAYER), "a copy: no refund (its MP is its owner's), the replay flag put back");
  g_spend = 0;

  // ---- Pluto + Serpent: a throw spent after the update gets its second sub-weapon, in the marked buttons' slot
  {
    make_nathan(0x6E1, 1);
    pl.Select(1, kActionPluto); pl.enabled = 1; save(pl);
    ResetProjectiles(B, PLAYER);
    constexpr uint32_t STAND = 0x40064000, INPUT = 0x40064100;
    Write(B, PLAYER + 0x60, STAND), Write(B, STAND + 12, INPUT);
    Write(B, EQUIP + 8 * 4, 0x61E), Write(B, EQUIP + 9 * 4, 0x61F);   // (slot 8 an axe, slot 9 (up) a knife)
    auto shots = [] {
      std::vector<uint32_t> art;
      for (unsigned i = 0; i < kProjCount; ++i)
        if (Read(B, ProjAddress(PLAYER, i))) art.push_back(LoadProjectile(B, ProjAddress(PLAYER, i)).first);
      return art;
    };
    ctx.r3.u64 = PLAYER;
    Write(B, INPUT, 0x10 | 4), Write(B, INPUT + 4, 0);   // B with up held at this update
    sub_836D1FC8(ctx, B);
    CHECK(shots().empty() && (Read(B, PLAYER + 7852) & 0xFFFF) == (0x10 | 4), "Pluto + Serpent: no MP spent, no shot; the buttons marked");
    Write(B, INPUT, 0);                                  // released by the next update
    Float(B, STATS + 8, Float(B, STATS + 8) - 5);        // (the throw, spent after the update)
    sub_836D1FC8(ctx, B);
    auto a = shots();
    CHECK(a.size() == 1 && a[0] == kArtCrashKnife, "Pluto + Serpent: a throw between updates: one extra, from the marked up slot (knife)");
    sub_836D1FC8(ctx, B);
    CHECK(shots().size() == 1, "and only once");
    ResetProjectiles(B, PLAYER);
    sub_836D1FC8(ctx, B);                                // (marks with nothing held)
    Float(B, STATS + 8, Float(B, STATS + 8) - 5);
    sub_836D1FC8(ctx, B);
    CHECK(shots().empty(), "Pluto + Serpent: MP gone without B held at the mark: no extra");
    make_nathan(0x6E1, 4);                               // another Pluto pair at the mark, with B and up held
    pl.Select(4, kActionPluto); pl.enabled = 1; save(pl);
    Write(B, PLAYER + 0x60, STAND), Write(B, INPUT, 0x10 | 4);
    sub_836D1FC8(ctx, B);
    CHECK(!(Read(B, PLAYER + 7852) & 0x40000000), "another pair: not marked as Pluto + Serpent");
    make_nathan(0x6E1, 1);                               // Serpent by the next update (its MP read after the mark)
    pl.Select(1, kActionPluto); pl.enabled = 1; save(pl);
    Write(B, PLAYER + 0x60, STAND), Write(B, INPUT, 0);
    Float(B, STATS + 8, 45);
    Float(B, PLAYER + 7848, 50);
    sub_836D1FC8(ctx, B);
    CHECK(shots().empty(), "Pluto + Serpent only after the throw: no extra (the throw's pair counts)");
    sub_836D1FC8(ctx, B);                                // (marks with Serpent, nothing held)
    Write(B, PLAYER + 7852, Read(B, PLAYER + 7852) | 0x10);
    Float(B, STATS + 8, Float(B, STATS + 8) - .9f);     // (a 1 MP throw read a little short)
    sub_836D1FC8(ctx, B);
    a = shots();
    CHECK(a.size() == 1 && a[0] == kArtCrashAxe, "Pluto + Serpent: a 1 MP throw read as .9: its extra (slot 8, an axe)");
    Write(B, PLAYER + 0x60, 0);
    ResetProjectiles(B, PLAYER);
  }

  // ---- CotM's DSS effect cues (VX_NATHN): Apollo + Thunderbird at the cast and every 30 ticks, Manticore at 27
  {
    make_nathan(0x6DD, 7);
    ResetProjectiles(B, PLAYER);
    DssState ap; ap.Select(7, kActionApollo); save(ap);
    Float(B, STATS + 8, 50);
    g_cues.clear();
    CHECK(CastOtherApollo(ctx, B, PLAYER, ap) && cue("VX_NAT_S332"), "Apollo + Thunderbird: VX_NAT_S332 at the cast");
    g_cues.clear();
    for (int f = 0; f < 31; ++f) UpdateProjectiles(ctx, B, PLAYER, ap, 1.0f / 60);
    CHECK(std::count(g_cues.begin(), g_cues.end(), std::string("VX_NAT_S332")) == 1, "Apollo + Thunderbird: again at 30 ticks, once");
    make_nathan(0x6DD, 5);
    ResetProjectiles(B, PLAYER);
    DssState am; am.Select(5, kActionApollo); save(am);
    Float(B, STATS + 8, 50);
    g_cues.clear();
    CHECK(CastOtherApollo(ctx, B, PLAYER, am), "Apollo + Manticore cast");
    for (int f = 0; f < 26; ++f) UpdateProjectiles(ctx, B, PLAYER, am, 1.0f / 60);
    const bool early = cue("VX_NAT_S329");
    for (int f = 0; f < 3; ++f) UpdateProjectiles(ctx, B, PLAYER, am, 1.0f / 60);
    CHECK(!early && std::count(g_cues.begin(), g_cues.end(), std::string("VX_NAT_S329")) == 1, "Apollo + Manticore: VX_NAT_S329 at 27 ticks, once");
    ResetProjectiles(B, PLAYER);
  }

  // ---- the terrain probes: the stage's floor push (823C2D80) and walls, not the water bit (823C2340)
  {
    Write(B, 0x8291D918, 0x40066000);
    CHECK(SolidTerrain(ctx, B, 300, 1190) && !SolidTerrain(ctx, B, 300, 1180), "SolidTerrain: the floor push finds a dry floor");
    make_nathan(0x6DD, 0);
    ResetProjectiles(B, PLAYER);
    Projectile bomb{}; bomb.kind = kProjArc; bomb.x = 300; bomb.y = 1150; bomb.vx = 60; bomb.vy = 0; bomb.life = 1.5f;
    bomb.first = kArtBomb; bomb.half_size = HalfSize(6, 6);
    AddProjectile(B, PLAYER, bomb);
    DssState ap; ap.Select(0, kActionApollo); save(ap);
    bool blasted = false; float by = 0;
    for (int f = 0; f < 60 && !blasted; ++f) {   // (the blast lasts 20 ticks: look every frame)
      UpdateProjectiles(ctx, B, PLAYER, ap, 1.0f / 60);
      for (unsigned i = 0; i < kProjCount; ++i) {
        const auto q = LoadProjectile(B, ProjAddress(PLAYER, i));
        if (Read(B, ProjAddress(PLAYER, i)) && q.kind == kProjBlast) blasted = true, by = q.y;
      }
    }
    CHECK(blasted && by < 1184 && by > 1160, "Apollo's bomb blasts at the floor (y 1184), not under it");
    // Diana + Golem's ground wave rides the floor and climbs the slope (it used to end at the first rising pixel)
    ResetProjectiles(B, PLAYER);
    Projectile wave{}; wave.kind = kProjGround; wave.x = 360; wave.y = 1180; wave.vx = 130; wave.life = 1.8f; wave.first = FxArt(43);
    AddProjectile(B, PLAYER, wave);
    DssState dg; dg.Select(3, kActionDiana); save(dg);
    for (int f = 0; f < 45; ++f) UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    const auto w = LoadProjectile(B, ProjAddress(PLAYER, 0));
    CHECK(Read(B, ProjAddress(PLAYER, 0)) == kProjGround && w.x > 440 && std::fabs(w.y - (floor_at(int(w.x)) - 4)) <= 2,
          "Diana + Golem's ground wave climbs the slope, 4 px above the floor");
    g_slope = 1;   // 45 degrees
    ResetProjectiles(B, PLAYER);
    AddProjectile(B, PLAYER, wave);
    for (int f = 0; f < 45; ++f) UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    const auto w45 = LoadProjectile(B, ProjAddress(PLAYER, 0));
    CHECK(Read(B, ProjAddress(PLAYER, 0)) == kProjGround && w45.x > 440 && std::fabs(w45.y - (floor_at(int(w45.x)) - 4)) <= 2,
          "Diana + Golem's ground wave climbs a 45 degree slope");
    ResetProjectiles(B, PLAYER);
    Projectile up = wave; up.x = 430; up.y = 1180;   // (cast facing uphill: spawned 30 px inside the slope)
    AddProjectile(B, PLAYER, up);
    for (int f = 0; f < 10; ++f) UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    CHECK(Read(B, ProjAddress(PLAYER, 0)) == kProjGround, "Diana + Golem's ground wave cast facing up a slope climbs out of it");
    ResetProjectiles(B, PLAYER);
    Projectile shot{}; shot.kind = kProjShot; shot.x = 380; shot.y = 1170; shot.vx = 200; shot.life = 2; shot.first = kArtDiana;
    shot.flags = kDieOnHit; shot.half_size = HalfSize(4, 4);
    AddProjectile(B, PLAYER, shot);
    bool puffed = false;
    for (int f = 0; f < 30 && !puffed; ++f) {
      UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
      const auto q = LoadProjectile(B, ProjAddress(PLAYER, 0));
      if (q.kind != kProjShot) puffed = true;
    }
    CHECK(!puffed, "a level shot fired up a floor slope flies on (walls only for level and rising motion, as Dana's)");
    ResetProjectiles(B, PLAYER);
    Float(B, OWNER + 0x8EC, 200), Float(B, OWNER + 0x8F0, 1100);   // (Nathan's centre, right of the wall)
    Projectile behind = shot; behind.x = 96; behind.y = 1100;   // (a familiar's shot spawned inside the wall behind Nathan)
    AddProjectile(B, PLAYER, behind);
    for (int f = 0; f < 10; ++f) UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    const auto out = LoadProjectile(B, ProjAddress(PLAYER, 0));
    CHECK(Read(B, ProjAddress(PLAYER, 0)) == kProjShot && out.x > 110, "a shot spawned inside a wall moves out of it (not puffed at once)");
    ResetProjectiles(B, PLAYER);
    Projectile into = shot; into.x = 130; into.y = 1100; into.vx = -200;   // (and one fired at the wall from outside still stops)
    AddProjectile(B, PLAYER, into);
    bool stopped = false;
    for (int f = 0; f < 20 && !stopped; ++f) {
      UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
      if (LoadProjectile(B, ProjAddress(PLAYER, 0)).kind != kProjShot) stopped = true;
    }
    CHECK(stopped, "a shot fired at a wall from outside stops at it");
    ResetProjectiles(B, PLAYER);
    Projectile deeper = shot; deeper.x = 96; deeper.y = 1100; deeper.vx = -200;   // (spawned in the wall, flying away from Nathan)
    AddProjectile(B, PLAYER, deeper);
    UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    CHECK(LoadProjectile(B, ProjAddress(PLAYER, 0)).kind != kProjShot, "a shot spawned in a wall flying deeper into it stops (no shooting through walls)");
    // an edge in the wall counts when the step moves it deeper: a shot whose left edge is in the wall, flying left toward
    // Nathan on the wall's far side, stops (the young free step needs the centre in terrain, not an edge)
    ResetProjectiles(B, PLAYER);
    Float(B, OWNER + 0x8EC, 50), Float(B, OWNER + 0x8F0, 1100);
    Projectile edge = shot; edge.x = 103; edge.y = 1100; edge.vx = -200; edge.half_size = HalfSize(4, 4);
    AddProjectile(B, PLAYER, edge);
    UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    CHECK(LoadProjectile(B, ProjAddress(PLAYER, 0)).kind != kProjShot, "an edge already in a wall stops a step that moves it deeper");
    // an Item Crash rock cast at Nathan's x with his back to the wall (its left edge in it) rises along the wall
    ResetProjectiles(B, PLAYER);
    Float(B, OWNER + 0x8EC, 105), Float(B, OWNER + 0x8F0, 1100);
    Projectile up_rock{}; up_rock.kind = kProjRock; up_rock.x = 105; up_rock.y = 1100; up_rock.vx = 0; up_rock.vy = -150;
    up_rock.life = 2.5f; up_rock.first = kArtCrashRock; up_rock.half_size = HalfSize(10, 10);
    AddProjectile(B, PLAYER, up_rock);
    for (int f = 0; f < 20; ++f) UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
    CHECK(LoadProjectile(B, ProjAddress(PLAYER, 0)).y < 1060, "a rock cast with its edge in a wall moves along it (no freeze)");
    // a rock falling diagonally onto a 45 degree slope bounces on it, never sinks into the ground under it
    g_slope = 1;
    ResetProjectiles(B, PLAYER);
    Projectile rock{}; rock.kind = kProjRock; rock.x = 420; rock.y = 1100; rock.vx = 90; rock.vy = 150; rock.life = 2.5f;
    rock.first = kArtCrashRock; rock.half_size = HalfSize(10, 10);
    AddProjectile(B, PLAYER, rock);
    float deepest = -1e9f;
    for (int f = 0; f < 90; ++f) {
      UpdateProjectiles(ctx, B, PLAYER, dg, 1.0f / 60);
      const auto q = LoadProjectile(B, ProjAddress(PLAYER, 0));
      if (q.kind == kProjRock) deepest = std::max(deepest, q.y - floor_at(int(q.x)));
    }
    CHECK(deepest < 4, "a rock falling onto a 45 degree slope stays above its surface (no sinking)");
    g_slope = 2;
    Float(B, OWNER + 0x8EC, 0), Float(B, OWNER + 0x8F0, 0);
    g_slope = 2;
    ResetProjectiles(B, PLAYER);
    Write(B, 0x8291D918, 0);
  }

  // ---- K1: the allocation
  std::memset(B + ALLOCATED, 0xFF, kSize);
  g_fn[0x40120000] = &fake_player_alloc;
  ctx.r3.u64 = 0x40120000, ctx.r4.u64 = 7;
  sub_836D0000(ctx, B);
  CHECK(ctx.r3.u32 == ALLOCATED && Read(B, ALLOCATED) == kVtable, "K1: 8192 bytes allocated, Nathan's vtable written");
  CHECK(!Replaying(B, ALLOCATED) && !Read(B, ALLOCATED + kWhipHit) && !Read(B, ALLOCATED + kSummonContacts),
        "K1: the tail and the summon contacts cleared");
  ctx.r3.u64 = 0;
  sub_836D0000(ctx, B);
  CHECK(ctx.r3.u32 == 0, "K1: no allocator, no player");

  std::printf("%d passed, %d failed\n", g_pass, g_fail);
  return g_fail ? 1 : 0;
}
