// bh_handles.h: the engine's handle table (spec v0.16/v0.17). Scripts see handles as Lua light userdata (or WASM i32,
// later) whose bits are kind | index | generation, so they compare and hash by value with no per-object cache and no
// weak tables. A stale handle (its slot freed or reused) or one of the wrong kind makes the call a no-op.
//   value (64 bits): bits 0-7 kind (never 0), 8-31 slot index (never 0), 32-63 generation (never 0)
// The generation is 32 bits (spec: >= 16) and a freed slot is reused only after 1 s (spec: >= 1 s), so a stale handle
// can't match a reused slot. Everything here is plain C under a short SRW leaf lock: no Lua call is ever made while
// it is held (v0.15 rule 1: callers copy what they need out, release, then build Lua values).
#pragma once
#include <windows.h>
#include <cstdint>

namespace bh {

enum Kind : uint8_t {
  K_NONE = 0,
  K_PLAYER,
  K_ENEMY,
  K_ACTOR,
  K_SHOT,
  K_STRIKE,
  K_HURTBOX,
  K_MODIFIER,
  K_RULE,
  K_CLAIM,
  K_TIMER,
  K_SOUND,
  K_HAZARD,
  K_RESULT,   // spend_mp's deferred result (v0.8)
  K_DATA,     // a hod.data view (v0.17: read directly by phase 1)
  K_MAX
};

static inline uint64_t handle_pack(Kind k, uint32_t index, uint32_t gen) {
  return (uint64_t)k | ((uint64_t)(index & 0xFFFFFF) << 8) | ((uint64_t)gen << 32);
}
static inline Kind handle_kind(uint64_t h) { return (Kind)(h & 0xFF); }
static inline uint32_t handle_index(uint64_t h) { return (uint32_t)(h >> 8) & 0xFFFFFF; }
static inline uint32_t handle_gen(uint64_t h) { return (uint32_t)(h >> 32); }

struct HandleSlot {
  uint32_t gen;       // current generation (bumped on release)
  uint8_t kind;       // K_NONE while free
  uint8_t pad;
  uint16_t mod;       // owning mod index (0xFFFF: the engine's own, e.g. players)
  uint64_t freed_ms;  // when it was released (reuse delay)
  uint64_t ref;       // engine payload: a game handle, a guest address or an engine index
  int32_t owner;      // owning player index (-1 none): limits count per owner (v0.3 B)
  uint32_t pad2;
};

// A fixed-capacity table. Free slots are reused in the order they were freed, once 1 s old; until then the table grows
// into never-used slots, and when it is full a make() fails (the caller returns nil: a soft limit, v0.3 B).
struct HandleTable {
  SRWLOCK lk;
  HandleSlot* slots;    // [cap]; slot 0 is never used
  uint32_t* fifo;       // freed indices, oldest first (a ring of cap entries)
  uint32_t cap, used;   // used: slots ever handed out (1..used-1)
  uint32_t head, count; // ring read position and length
  uint64_t reuse_ms;    // 1000
};

static bool handles_init(HandleTable& t, uint32_t cap) {
  if (cap < 2 || cap > 0xFFFFFF) return false;
  t.lk = SRWLOCK_INIT;
  t.slots = (HandleSlot*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(HandleSlot) * (size_t)cap);
  t.fifo = (uint32_t*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(uint32_t) * (size_t)cap);
  if (!t.slots || !t.fifo) return false;
  t.cap = cap;
  t.used = 1;
  t.head = t.count = 0;
  t.reuse_ms = 1000;
  return true;
}

// A new handle of kind k, or 0 when none can be given (full, or every free slot freed less than 1 s ago)
static uint64_t handle_make(HandleTable& t, Kind k, uint16_t mod, int32_t owner, uint64_t ref, uint64_t now_ms) {
  if (k == K_NONE || k >= K_MAX || !t.slots) return 0;
  AcquireSRWLockExclusive(&t.lk);
  uint32_t i = 0;
  if (t.count && now_ms - t.slots[t.fifo[t.head]].freed_ms >= t.reuse_ms) {
    i = t.fifo[t.head];
    t.head = (t.head + 1) % t.cap;
    t.count--;
  } else if (t.used < t.cap) {
    i = t.used++;
    t.slots[i].gen = 0;
  }
  uint64_t h = 0;
  if (i) {
    HandleSlot& s = t.slots[i];
    if (++s.gen == 0) s.gen = 1;
    s.kind = k;
    s.mod = mod;
    s.owner = owner;
    s.ref = ref;
    h = handle_pack(k, i, s.gen);
  }
  ReleaseSRWLockExclusive(&t.lk);
  return h;
}

// Looks a handle up: true (and its slot copied out) only if it is live, of kind want (K_NONE: any) and current
static bool handle_get(HandleTable& t, uint64_t h, Kind want, HandleSlot* out) {
  uint32_t i = handle_index(h);
  Kind k = handle_kind(h);
  if (!t.slots || !i || i >= t.cap || k == K_NONE || k >= K_MAX || (want != K_NONE && k != want)) return false;
  AcquireSRWLockShared(&t.lk);
  const HandleSlot& s = t.slots[i];
  bool ok = i < t.used && s.kind == k && s.gen == handle_gen(h);
  if (ok && out) *out = s;
  ReleaseSRWLockShared(&t.lk);
  return ok;
}

// Sets a live handle's owning player (a player's handle made by its spawn before its update named its index)
static bool handle_set_owner(HandleTable& t, uint64_t h, int32_t owner) {
  uint32_t i = handle_index(h);
  Kind k = handle_kind(h);
  if (!t.slots || !i || i >= t.cap || k == K_NONE || k >= K_MAX) return false;
  AcquireSRWLockExclusive(&t.lk);
  HandleSlot& s = t.slots[i];
  bool ok = i < t.used && s.kind == k && s.gen == handle_gen(h);
  if (ok) s.owner = owner;
  ReleaseSRWLockExclusive(&t.lk);
  return ok;
}

// A handle as WebAssembly sees it (spec §8.3: i32 with generation): its slot index (16 bits: the table has 65536) and
// the low 16 bits of its generation; never 0 (slot 0 is never used)
static int32_t wasm_handle(uint64_t h) {
  return (int32_t)((uint32_t)(handle_index(h) & 0xFFFF) | (handle_gen(h) & 0xFFFF) << 16);
}
// The live handle a WASM i32 names (wasm_handle's inverse: the slot's current handle when its generation's low 16 bits
// match), or 0
static uint64_t handle_of_wasm_in(HandleTable& t, int32_t w) {
  uint32_t i = (uint32_t)w & 0xFFFF, g = (uint32_t)w >> 16;
  if (!t.slots || !i || i >= t.cap) return 0;
  uint64_t h = 0;
  AcquireSRWLockShared(&t.lk);
  const HandleSlot& s = t.slots[i];
  if (i < t.used && s.kind != K_NONE && (s.gen & 0xFFFF) == g) h = handle_pack((Kind)s.kind, i, s.gen);
  ReleaseSRWLockShared(&t.lk);
  return h;
}

// Frees a live handle's slot (its generation moves on: every copy of the handle goes stale at once)
static bool handle_release(HandleTable& t, uint64_t h, uint64_t now_ms) {
  uint32_t i = handle_index(h);
  if (!t.slots || !i || i >= t.cap) return false;
  AcquireSRWLockExclusive(&t.lk);
  HandleSlot& s = t.slots[i];
  bool ok = i < t.used && s.kind != K_NONE && s.kind == handle_kind(h) && s.gen == handle_gen(h);
  if (ok) {
    s.kind = K_NONE;
    if (++s.gen == 0) s.gen = 1;
    s.freed_ms = now_ms;
    s.ref = 0;
    t.fifo[(t.head + t.count) % t.cap] = i;   // (count < cap: a slot is in the ring at most once)
    t.count++;
  }
  ReleaseSRWLockExclusive(&t.lk);
  return ok;
}

// Frees every handle a mod owns (its fail-closed undo, v0.2 §2); calls fn(slot copy) for each first, outside the lock
// is the caller's job: fn here must not call Lua or take locks (it only records what to undo).
template <class F>
static int handle_release_mod(HandleTable& t, uint16_t mod, uint64_t now_ms, F fn) {
  int n = 0;
  if (!t.slots) return 0;
  AcquireSRWLockExclusive(&t.lk);
  for (uint32_t i = 1; i < t.used; i++) {
    HandleSlot& s = t.slots[i];
    if (s.kind == K_NONE || s.mod != mod) continue;
    fn(s, handle_pack((Kind)s.kind, i, s.gen));
    s.kind = K_NONE;
    if (++s.gen == 0) s.gen = 1;
    s.freed_ms = now_ms;
    s.ref = 0;
    t.fifo[(t.head + t.count) % t.cap] = i;
    t.count++;
    n++;
  }
  ReleaseSRWLockExclusive(&t.lk);
  return n;
}

// Live handles of one kind a mod's owner holds (limits per owner, v0.3 B)
static int handle_count(HandleTable& t, uint16_t mod, int32_t owner, Kind k) {
  int n = 0;
  if (!t.slots) return 0;
  AcquireSRWLockShared(&t.lk);
  for (uint32_t i = 1; i < t.used; i++) {
    const HandleSlot& s = t.slots[i];
    n += s.kind == k && s.mod == mod && s.owner == owner;
  }
  ReleaseSRWLockShared(&t.lk);
  return n;
}

}  // namespace bh
