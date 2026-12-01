// bh_objects.h: the game objects scripts can name (spec §4, §5.1, v0.16/v0.17 handles, v0.3 C queues): a registry
// from an object's guest address to its handle, and the queue of object events (spawn, remove, death) that the
// proxy's hooks push from any worker, inside game locks too, and the engine drains at its next global frame point.
//   - one handle per live object: K_PLAYER, K_ENEMY, K_ACTOR or K_SHOT (the hook says which), made at its first
//     sighting (a spawn, a death, a player's update); an address seen again with another kind is a new object (the
//     old handle is released first); a remove releases it (every copy of the handle goes stale at once);
//   - stage_start and stage_end release every handle: none outlives its stage;
//   - an open-addressing table of 4096 slots (filled to 3/4 at most) under one SRW lock, nothing called under it but
//     the handle table's leaf lock;
//   - the queue holds 1024 events (v0.3 C: "off-thread event queue 1024 per frame"); a full queue drops the newest,
//     counted and logged at stage_end. Hooks only push: no script runs inside a game lock (v0.5).
#pragma once
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "bh_handles.h"
#include "bh_clock.h"

namespace bh {

static HandleTable g_handles;   // (the engine's handle table: handles_init at boot)
static uint64_t handle_of_wasm(int32_t w) { return handle_of_wasm_in(g_handles, w); }

static const uint32_t kObjSlots = 4096;
static const uint32_t kObjMax = kObjSlots / 4 * 3;
static const uint32_t kObjTomb = 1;   // (a removed slot: guest addresses are 4-aligned, never 1)

struct ObjSlot {
  uint32_t guest;   // 0 free, kObjTomb removed
  uint8_t kind;
  uint64_t h;
  uint8_t early;    // 1: made by a script call before the object's spawn event was drained (that event adopts it);
                    // 2: a script call's handle of an object that gets no events (hod.exists drops it once gone)
};
static ObjSlot g_objs[kObjSlots];
static uint32_t g_nobjs, g_ntombs;   // live entries; removed slots (a lookup of an unknown address probes past them)
static SRWLOCK g_objs_lk = SRWLOCK_INIT;

// Under g_objs_lk (exclusive): marks slot s removed; past an eighth of the table in removed slots, the live entries
// are put back into a clean table at an eighth (a long stage of many shots would otherwise make every miss probe all 4096)
static void obj_tomb(int s) {
  static ObjSlot s_tmp[kObjSlots];
  g_objs[s].guest = kObjTomb;
  g_nobjs--;
  if (++g_ntombs <= kObjSlots / 8) return;
  uint32_t n = 0;
  for (uint32_t i = 0; i < kObjSlots; i++)
    if (g_objs[i].guest > kObjTomb) s_tmp[n++] = g_objs[i];
  memset(g_objs, 0, sizeof g_objs);
  for (uint32_t k = 0; k < n; k++) {
    uint32_t i = (((s_tmp[k].guest >> 2) * 2654435761u) >> 20);
    while (g_objs[i].guest) i = (i + 1) & (kObjSlots - 1);
    g_objs[i] = s_tmp[k];
  }
  g_ntombs = 0;
}

static inline bool obj_kind_ok(Kind k) { return k == K_PLAYER || k == K_ENEMY || k == K_ACTOR || k == K_SHOT; }

static const char* obj_kind_name(Kind k) {
  switch (k) {
    case K_PLAYER: return "player";
    case K_ENEMY: return "enemy";
    case K_ACTOR: return "actor";
    case K_SHOT: return "shot";
    default: return "";
  }
}

static Kind obj_kind_of_name(const char* s) {
  for (Kind k : {K_PLAYER, K_ENEMY, K_ACTOR, K_SHOT})
    if (!strcmp(s, obj_kind_name(k))) return k;
  return K_NONE;
}

static inline uint32_t obj_hash(uint32_t guest) { return ((guest >> 2) * 2654435761u) >> 20; }   // (the top 12 bits)

// The slot of guest, or -1 (under g_objs_lk)
static int obj_slot(uint32_t guest) {
  for (uint32_t i = obj_hash(guest), n = 0; n < kObjSlots; i = (i + 1) & (kObjSlots - 1), n++) {
    if (g_objs[i].guest == guest) return (int)i;
    if (!g_objs[i].guest) return -1;
  }
  return -1;
}

// The live handle of the object at guest (any kind), or 0
static uint64_t obj_find(uint32_t guest, Kind* kind = nullptr) {
  if (guest <= kObjTomb) return 0;
  AcquireSRWLockShared(&g_objs_lk);
  int s = obj_slot(guest);
  uint64_t h = s >= 0 ? g_objs[s].h : 0;
  if (s >= 0 && kind) *kind = (Kind)g_objs[s].kind;
  ReleaseSRWLockShared(&g_objs_lk);
  return h;
}

// The handle of the object at guest as kind k, made when it has none (or had one of another kind: released first).
// owner: the player index for K_PLAYER (-1 otherwise). 0 when the table or the handle table is full.
static uint64_t obj_get(uint32_t guest, Kind k, int32_t owner = -1, uint8_t early = 0) {
  if (guest <= kObjTomb || !obj_kind_ok(k)) return 0;
  Kind have = K_NONE;
  uint64_t h = obj_find(guest, &have);
  if (h && have == k) {
    // (a player's handle made by its spawn event has no player index yet: its update names it, which hod.heal,
    //  hod.add_mastery and draw_body's owner need; game test 2026-11-29: heals were refused)
    HandleSlot hs;
    if (owner >= 0 && handle_get(g_handles, h, k, &hs) && hs.owner != owner) handle_set_owner(g_handles, h, owner);
    return h;
  }
  AcquireSRWLockExclusive(&g_objs_lk);
  int s = obj_slot(guest);
  if (s >= 0 && g_objs[s].kind == k) {   // (made by another worker meanwhile)
    h = g_objs[s].h;
    ReleaseSRWLockExclusive(&g_objs_lk);
    return h;
  }
  if (s >= 0) {   // (the address now holds another kind of object: the old one is gone)
    handle_release(g_handles, g_objs[s].h, now_ms());
    obj_tomb(s);
  }
  h = 0;
  if (g_nobjs < kObjMax && (h = handle_make(g_handles, k, 0xFFFF, owner, guest, now_ms()))) {
    uint32_t i = obj_hash(guest);
    while (g_objs[i].guest > kObjTomb) i = (i + 1) & (kObjSlots - 1);
    if (g_objs[i].guest == kObjTomb) g_ntombs--;
    g_objs[i] = {guest, (uint8_t)k, h, early};   // (the mark only on a handle made here, under the same lock)
    g_nobjs++;
  }
  ReleaseSRWLockExclusive(&g_objs_lk);
  return h;
}

// A handle a script call makes for an object it just made (hod.spawn_shot, hod.cast_skill, hod.soul_orb): the object's
// spawn event, queued during the game call and drained at the next frame point, adopts it (obj_adopt_early) instead of
// taking it for a lost remove's. Only for objects that get spawn events (their kind's flags), else the mark would let a
// later object at the same address adopt a dead one's handle.
static uint64_t obj_get_early(uint32_t guest, Kind k) { return obj_get(guest, k, -1, 1); }
// Whether the live handle h at guest carries the early mark (cleared: one spawn event adopts it)
static bool obj_adopt_early(uint32_t guest, uint64_t h) {
  AcquireSRWLockExclusive(&g_objs_lk);
  int s = obj_slot(guest);
  bool yes = s >= 0 && g_objs[s].h == h && g_objs[s].early == 1;
  if (yes) g_objs[s].early = 0;
  ReleaseSRWLockExclusive(&g_objs_lk);
  return yes;
}

// A handle of an object that gets no events (early mark 2), taken out of the registry when it is still h's: true then
static bool obj_forget_eventless(uint32_t guest, uint64_t h) {
  AcquireSRWLockExclusive(&g_objs_lk);
  int s = obj_slot(guest);
  bool yes = s >= 0 && g_objs[s].h == h && g_objs[s].early == 2;
  if (yes) obj_tomb(s);
  ReleaseSRWLockExclusive(&g_objs_lk);
  return yes;
}

// Takes the object at guest out of the registry: its handle (still live: the caller releases it after the remove
// event), or 0
static uint64_t obj_forget(uint32_t guest) {
  if (guest <= kObjTomb) return 0;
  AcquireSRWLockExclusive(&g_objs_lk);
  int s = obj_slot(guest);
  uint64_t h = 0;
  if (s >= 0) {
    h = g_objs[s].h;
    obj_tomb(s);
  }
  ReleaseSRWLockExclusive(&g_objs_lk);
  return h;
}

// stage_start / stage_end: every object handle goes stale; the table starts empty (tombstones cleared)
static void obj_release_all() {
  AcquireSRWLockExclusive(&g_objs_lk);
  uint64_t t = now_ms();
  for (uint32_t i = 0; i < kObjSlots; i++) {
    if (g_objs[i].guest > kObjTomb) handle_release(g_handles, g_objs[i].h, t);
    g_objs[i] = {};
  }
  g_nobjs = 0;
  g_ntombs = 0;
  ReleaseSRWLockExclusive(&g_objs_lk);
}

// --- the queue of object events ---------------------------------------------------------------------------------------

static const uint32_t kObjQueue = 1024;
struct ObjEvent {
  uint8_t ev;     // EV_SPAWN, EV_REMOVE, EV_DEATH, EV_REVIVE, EV_HIT (bh_lua.h)
  uint8_t kind;
  uint8_t kind2;  // EV_HIT: the attacker's kind (K_NONE: none known)
  uint32_t guest;
  uint32_t guest2;   // EV_HIT: the attacker (0: none known)
  float amount;      // EV_HIT: HP lost
  uint32_t bits;     // EV_HIT: the attack's element and status bits; EV_NET: mod tag << 16 | name tag
  uint32_t strike;   // EV_HIT: the strike's tag (slot << 20 | generation; 0: not a strike's hit, bh_strike.h)
};
static ObjEvent g_objq[kObjQueue];
static uint32_t g_objq_n;
static SRWLOCK g_objq_lk = SRWLOCK_INIT;
static volatile LONG g_objq_dropped;

// From a hook (any worker, any lock held): queues the event, or drops it when the queue is full
static void obj_push(uint8_t ev, uint32_t guest, Kind k, uint32_t guest2 = 0, Kind k2 = K_NONE, float amount = 0,
                     uint32_t bits = 0, uint32_t strike = 0) {
  if (guest <= kObjTomb) return;
  AcquireSRWLockExclusive(&g_objq_lk);
  bool ok = g_objq_n < kObjQueue;
  if (ok) g_objq[g_objq_n++] = {ev, (uint8_t)k, (uint8_t)k2, guest, guest2, amount, bits, strike};
  ReleaseSRWLockExclusive(&g_objq_lk);
  if (!ok) InterlockedIncrement(&g_objq_dropped);
}

// Takes every queued event (in order) into out (kObjQueue entries); returns how many
static uint32_t obj_take(ObjEvent* out) {
  AcquireSRWLockExclusive(&g_objq_lk);
  uint32_t n = g_objq_n;
  memcpy(out, g_objq, sizeof(ObjEvent) * n);
  g_objq_n = 0;
  ReleaseSRWLockExclusive(&g_objq_lk);
  return n;
}

static void obj_queue_clear() {
  AcquireSRWLockExclusive(&g_objq_lk);
  g_objq_n = 0;
  ReleaseSRWLockExclusive(&g_objq_lk);
}

}  // namespace bh
