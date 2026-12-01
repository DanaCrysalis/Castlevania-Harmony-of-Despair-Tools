// Shared helpers of the CotM enemy modules (tools/cotmmodule, the Catacombs port: docs/research/CATACOMBS_PORT.md
// 2.3-2.6 and 4.2). Every module source includes its generated header first (COTM_MODULE_HEADER), then this.
//
// Rules the module code keeps (the same as the HoD proxy's host code):
//   - no thread_local, and nothing at namespace scope that needs dynamic initialisation: the locks and pointers here
//     are constant-initialised; each module's state (maps, vectors, its random generator) is a heap object made at
//     first use, under the module's lock (Lazy);
//   - no files next to the exe: Dana's tuning files are compiled-in constants (Q12, his final values);
//   - before any of its own code runs, a module checks the game's code words at the exe addresses it relies on
//     (kExeWords: v0.6.0); on any mismatch, or where the host can't read them, every override runs the template's own
//     function instead (the 8-bit Bat, Legion, Legion's falling body, the R. Zombie soul) and one line is logged.
#pragma once
#include <atomic>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <immintrin.h>
#include <rex/memory/utils.h>

// (the host calls the module needs from kernel32, which every module imports already; windows.h is used when the
// module's header brought it)
#if defined(_WINDOWS_) || defined(_MEMORYAPI_H_)
using CotmMbi = MEMORY_BASIC_INFORMATION;
#else
struct CotmMbi {
  void* BaseAddress;
  void* AllocationBase;
  unsigned long AllocationProtect;
  unsigned short PartitionId;
  unsigned long long RegionSize;
  unsigned long State, Protect, Type;
};
extern "C" __declspec(dllimport) unsigned long long __stdcall VirtualQuery(const void*, CotmMbi*, unsigned long long);
#endif
#if !defined(_WINDOWS_) && !defined(_PROCESSTHREADSAPI_H_)
extern "C" __declspec(dllimport) unsigned long __stdcall GetCurrentThreadId(void);
#endif

// Diagnostic logging (Dana's [pworm] / [cerb] / [bomber] lines): off unless COTM_VERBOSE is defined. COTM_NOTE is for
// the few one-time lines that stay (a guard that failed, a shot that never linked).
#ifdef COTM_VERBOSE
#define COTM_LOG(...) REXLOG_INFO(__VA_ARGS__)
#else
#define COTM_LOG(...) ((void)0)
#endif
#define COTM_NOTE(...) REXLOG_INFO(__VA_ARGS__)

namespace cotm {

inline uint32_t Read(uint8_t* base, uint32_t a) { return rex::memory::load_and_swap<uint32_t>(base + a); }
inline void Put(uint8_t* base, uint32_t a, uint32_t v) { rex::memory::store_and_swap<uint32_t>(base + a, v); }
inline float Float(uint8_t* base, uint32_t a) { return std::bit_cast<float>(Read(base, a)); }
inline void Float(uint8_t* base, uint32_t a, float v) { Put(base, a, std::bit_cast<uint32_t>(v)); }
inline void Put16(uint8_t* base, uint32_t a, uint16_t v) { rex::memory::store_and_swap<uint16_t>(base + a, v); }

// A recursive spin lock that is constant-initialised (no constructor runs at load) and needs no thread_local: the
// owner is the thread id. Contention is next to none (the game's updates run on one thread).
class Lock {
 public:
  void lock() {
    const unsigned long me = GetCurrentThreadId();
    if (owner_.load(std::memory_order_acquire) == me) { ++depth_; return; }
    unsigned long free_ = 0;
    while (!owner_.compare_exchange_weak(free_, me, std::memory_order_acquire)) { free_ = 0; _mm_pause(); }
    depth_ = 1;
  }
  void unlock() {
    if (--depth_ == 0) owner_.store(0, std::memory_order_release);
  }
 private:
  std::atomic<unsigned long> owner_{0};
  unsigned depth_ = 0;
};
using Hold = std::lock_guard<Lock>;

// A module's state, made at first use (the caller holds the module's lock). Never freed: it lives as long as the
// module's library.
template <class T> T& Lazy(T*& p) {
  if (!p) p = new T();
  return *p;
}

// Memory the host may read: committed, not guarded, one region (as the HoD proxy's gok and hodai_engine's readable).
inline bool Readable(uint8_t* base, uint32_t a, uint32_t n) {
  if (!a || uint64_t(a) + n > 0x100000000ull) return false;
  const uint8_t* p = base + a;
  CotmMbi m;
  if (!VirtualQuery(p, &m, sizeof m) || m.State != 0x1000 /* MEM_COMMIT */) return false;
  if (m.Protect & (0x01 /* PAGE_NOACCESS */ | 0x100 /* PAGE_GUARD */)) return false;
  return p + n <= static_cast<const uint8_t*>(m.BaseAddress) + m.RegionSize;
}

constexpr uint32_t BlWord(uint32_t pc, uint32_t target) { return 0x48000001u | ((target - pc) & 0x03FFFFFCu); }

// ---- the exe addresses the modules rely on (CATACOMBS_PORT.md 2.5), v0.6.0 ------------------------------------------
constexpr uint32_t kFloorPush = 0x823C2D80;     // (x, y, out 0, fall-through 0) -> px up out of a floor or ledge
constexpr uint32_t kCeilingPush = 0x823C29C8;   // the same against ceilings
constexpr uint32_t kWallA = 0x823C2468, kWallB = 0x823C2720;   // the wall queries (shield_rod.cpp Wall())
constexpr uint32_t kSkillFactory = 0x82487EF8;  // (kind, ID, owner handle, &x/y, facing, 0, level, 0): a player shot
constexpr uint32_t kHandleTable = 0x8291D9F0;   // [ ]+0xAC: 16-byte entries {handle, object}, by handle & 0xFFFF
constexpr uint32_t kStageMap = 0x8291D918;      // the stage pointer (0 between stages)

struct CodeWord { uint32_t at, word; };
// Each word is what the recompiled game's own disassembly shows at that address (test_cotmmodule.py checks them against
// the generated code where the build tree is there); the handle table's resolve is hodai_engine.cpp's (kResolve).
inline constexpr CodeWord kExeWords[] = {
    // the floor query: mflr r12; bl __savegprlr_23; lis r11,0x8292; mr r25,r6; lwz r27,-0x26E8(r11) (*0x8291D918)
    {0x823C2D80, 0x7D8802A6u}, {0x823C2D84, BlWord(0x823C2D84, 0x827566A4)}, {0x823C2D88, 0x9421FE60u},
    {0x823C2D8C, 0x3D608292u}, {0x823C2D9C, 0x7CD93378u}, {0x823C2DA0, 0x836BD918u},
    // the ceiling query: mflr r12; bl __savegprlr_24; stwu r1,-416(r1); lis r11,0x8292; lwz r27,-0x26E8(r11)
    {0x823C29C8, 0x7D8802A6u}, {0x823C29CC, BlWord(0x823C29CC, 0x827566A8)}, {0x823C29D0, 0x9421FE60u},
    {0x823C29D4, 0x3D608292u}, {0x823C29E8, 0x836BD918u},
    // the two wall queries: mflr r12; bl __savegprlr_25; stwu r1,-176(r1); lis r11,0x8292; lwz r31,-0x26E8(r11)
    {0x823C2468, 0x7D8802A6u}, {0x823C246C, BlWord(0x823C246C, 0x827566AC)}, {0x823C2470, 0x9421FF50u},
    {0x823C2474, 0x3D608292u}, {0x823C2488, 0x83EBD918u},
    {0x823C2720, 0x7D8802A6u}, {0x823C2724, BlWord(0x823C2724, 0x827566AC)}, {0x823C2728, 0x9421FF50u},
    {0x823C272C, 0x3D608292u}, {0x823C2740, 0x83EBD918u},
    // the skill factory: mflr r12; bl __savegprlr_24; stwu r1,-160(r1); mr r24,r3; cmplwi cr6,r3,11
    {0x82487EF8, 0x7D8802A6u}, {0x82487EFC, BlWord(0x82487EFC, 0x827566A8)}, {0x82487F00, 0x9421FF60u},
    {0x82487F04, 0x7C781B78u}, {0x82487F24, 0x2B03000Bu},
    // the handle table's resolve in sub_8225AE50: lis r11,0x8292; rlwinm r10,r4,4,12,27; lwz r11,-0x2610(r11)
    // (*0x8291D9F0); lwz r11,0xAC(r11); add r11,r11,r10; lwz r10,0(r11); cmplw cr6,r10,r4
    {0x8225AE5C, 0x3D608292u}, {0x8225AE60, 0x548A2336u}, {0x8225AE64, 0x816BD9F0u}, {0x8225AE68, 0x816B00ACu},
    {0x8225AE6C, 0x7D6B5214u}, {0x8225AE70, 0x814B0000u}, {0x8225AE74, 0x7F0A2040u},
};

inline std::atomic<int> g_exe_ok{-1};   // -1 not checked yet, 0 not the game the modules know, 1 checked

// True when the game's code is the v0.6.0 the modules were made for (checked once). `tag` names the module in the
// one line logged when it is not.
inline bool ExeOk(uint8_t* base, const char* tag) {
  int v = g_exe_ok.load(std::memory_order_acquire);
  if (v < 0) {
    uint32_t bad = 0;
    for (const CodeWord& w : kExeWords)
      if (!Readable(base, w.at, 4) || Read(base, w.at) != w.word) { bad = w.at; break; }
    v = bad ? 0 : 1;
    g_exe_ok.store(v, std::memory_order_release);
    if (bad)
      COTM_NOTE("[{}] the game's code at {:08X} is not the v0.6.0 the CotM modules know: the template's own code runs",
                tag, bad);
  }
  return v == 1;
}

// ---- guest calls ------------------------------------------------------------------------------------------------
// A guest function with up to four arguments, in a frame of its own below the caller's (r5 / r6 always set: the
// terrain queries take four, and leftover registers crashed 823C29C8 -> 823C2720, Dana 2026-11-21).
inline uint32_t CallGuest(const PPCContext& caller, uint8_t* base, uint32_t fn, uint32_t r3, uint32_t r4 = 0,
                          uint32_t r5 = 0, uint32_t r6 = 0) {
  PPCContext ctx = caller;
  ctx.r1.u32 = (caller.r1.u32 - 0x200) & ~15u;
  Put(base, ctx.r1.u32, caller.r1.u32);
  ctx.r3.u64 = r3; ctx.r4.u64 = r4; ctx.r5.u64 = r5; ctx.r6.u64 = r6;
  REX_CALL_INDIRECT_FUNC(fn);
  return ctx.r3.u32;
}

// A terrain query at (x, y): its answer (0: nothing there). Nothing is asked between stages.
inline int32_t Terrain(const PPCContext& ctx, uint8_t* base, uint32_t fn, float x, float y) {
  if (!Read(base, kStageMap) || !std::isfinite(x) || !std::isfinite(y)) return 0;
  return int32_t(CallGuest(ctx, base, fn, uint32_t(int32_t(std::floor(x))), uint32_t(int32_t(std::floor(y)))));
}
inline bool Solid(const PPCContext& ctx, uint8_t* base, uint32_t fn, float x, float y) {
  return Terrain(ctx, base, fn, x, y) != 0;
}
inline bool AnyTerrain(const PPCContext& ctx, uint8_t* base, float x, float y) {
  return Solid(ctx, base, kFloorPush, x, y) || Solid(ctx, base, kCeilingPush, x, y) ||
         Solid(ctx, base, kWallA, x, y) || Solid(ctx, base, kWallB, x, y);
}

// ---- the DLL-shot request list (an enemy module object's +0x1C8: +0x1CC begin, +0x1D0 end, +0x1D4 capacity end) ----
// The game's generic DLL enemy (82252BB0) fires every request each frame and clears the list; slot 1's requests are
// the preloads it reads when it builds the enemy (82250F78). The list grows with the module's game allocator and free
// (pointers the game writes into module globals when it loads the module).
constexpr uint32_t kRequest = 0x3C;
constexpr uint32_t kEnemyShot = 0xB;            // category: enemy shot
constexpr uint32_t kHarmless = 0x40000000;

// Room for one more request at the list's end (zeroed); its address, 0 if none.
inline uint32_t NewRequest(const PPCContext& caller, uint8_t* base, uint32_t o, uint32_t alloc_ptr, uint32_t free_ptr) {
  const uint32_t v = o + 0x1C8;
  const uint32_t begin = Read(base, v + 4), end = Read(base, v + 8), cap = Read(base, v + 0xC);
  uint32_t at = 0;
  if (begin && end >= begin && cap >= end + kRequest) {
    at = end;
  } else {
    const uint32_t size = begin && end > begin ? (end - begin) / kRequest : 0;
    const uint32_t count = size * 2 > 8 ? size * 2 : 8;
    const uint32_t alloc = Read(base, alloc_ptr), release = Read(base, free_ptr);
    if (!alloc) return 0;
    const uint32_t fresh = CallGuest(caller, base, alloc, count * kRequest);
    if (!fresh) return 0;
    if (size) std::memcpy(base + fresh, base + begin, size * kRequest);
    if (begin && release) CallGuest(caller, base, release, begin);
    Put(base, v + 4, fresh);
    Put(base, v + 0xC, fresh + count * kRequest);
    at = fresh + size * kRequest;
  }
  std::memset(base + at, 0, kRequest);
  Put(base, v + 8, at + kRequest);
  return at;
}

// The defaults of Legion's request initialiser (DLL_Region 0x8BF10000): a preload request as it is.
inline void RequestDefaults(uint8_t* base, uint32_t r, uint32_t category, uint32_t id, uint32_t attrs = kHarmless) {
  Put(base, r + 0x10, category);
  Put(base, r + 0x14, id);
  Float(base, r + 0x24, 1.0f);
  Put(base, r + 0x28, attrs);
  Float(base, r + 0x2C, 5.0f);
  base[r + 0x30] = 1;
  Float(base, r + 0x34, -1.0f);
  Put(base, r + 0x38, 0xFFFFFFFF);
}

// A fire request, filled as Legion fills its body request (DLL_Region 0x8BF14968): position, the marker the shot gets
// at its +0x21C (request +0x18), power x the row's attack (vtable +0x260, +0x1F0), the touch attributes, the registry
// path (+0x30 = 0), the owner's handle.
inline void FillShot(uint8_t* base, uint32_t r, uint32_t o, float x, float y, uint32_t marker, float power,
                     uint32_t attrs) {
  Float(base, r + 0x00, x);
  Float(base, r + 0x04, y);
  Put(base, r + 0x18, marker);
  Put(base, r + 0x20, 0);
  Float(base, r + 0x24, Float(base, o + 0x1F0) * power);
  Put(base, r + 0x28, attrs);
  Float(base, r + 0x2C, Float(base, o + 0x1E0));   // vtable +0x254
  base[r + 0x30] = 0;
  Float(base, r + 0x34, 65.536f * 18.0f);
  const uint32_t owner = Read(base, o + 0x2C8);
  Put(base, r + 0x38, owner ? Read(base, owner + 0x18) : 0xFFFFFFFF);
}

// The frame time the game passes in f1 (seconds), or 1/60 when it is not believable.
inline float FrameTime(const PPCContext& ctx) {
  const float frame = float(ctx.f1.f64);
  return frame > 0 && frame < 1 ? frame : 1.0f / 60;
}

// The 8-bit Skeleton's gravity and floor collision (DLL_FCskl slot 2, 0x88511670): vtable +0x28C(1) stores +0x229;
// bytes +0x268..+0x26B; terrain sensor floats; the 8-bit floor walkers' terrain mask.
inline void GiveGravity(uint8_t* base, uint32_t o, float floor_sensor) {
  base[o + 0x229] = 1;
  for (uint32_t b = 0x268; b <= 0x26B; ++b) base[o + b] = 1;
  Float(base, o + 0x23C, 12.0f);
  Float(base, o + 0x240, 0.0f);
  Float(base, o + 0x244, -34.0f);
  Float(base, o + 0x248, -8.0f);
  Float(base, o + 0x24C, -14.0f);
  Float(base, o + 0x250, floor_sensor);
  Put(base, o + 0x44A0, 0x24012);
  Put(base, o + 0x44A4, 0);
  Float(base, o + 0x254, -14.0f);
  if (const uint32_t sprite = Read(base, o + 0x2B8)) base[sprite + 0x66] = 1;
}

// The end of the Bat's update: the sprite's position pair (+0x40) copied to +0xC4.
inline void BatSpriteSync(uint8_t* base, uint32_t o) {
  if (const uint32_t sprite = Read(base, o + 0x2B8)) std::memcpy(base + sprite + 0xC4, base + sprite + 0x40, 8);
}

// An animation request on a sprite layer (the Bat's flight start): sent once per change by the caller.
inline void SpriteRequest(uint8_t* base, uint32_t sprite, uint32_t anim) {
  Put(base, sprite + 0x00, anim);
  Float(base, sprite + 0x54, 0.0f);
  base[sprite + 0x2B] = 1;
  base[sprite + 0x28] = 0;
  base[sprite + 0x1C] = 1;            // apply
  Float(base, sprite + 0x10, 1.0f);   // playback speed
}

}  // namespace cotm
