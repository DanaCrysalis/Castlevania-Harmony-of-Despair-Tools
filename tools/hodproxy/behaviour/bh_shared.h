// bh_shared.h: a mod's hod.shared store (spec §2, §5.10, v0.3 B caps): values copied in and out between the mod's
// scripts (its Lua state and its WASM modules), never shared references.
//   - at most 256 keys and 256 KB per mod (keys and values, counted in the mod's 16 MB too); keys are strings of
//     1-64 bytes;
//   - a value is a boolean, a number (integers kept as integers), a string of at most 4 KB, or a flat table: up to
//     256 entries, keys strings (≤64 bytes) or integers, values booleans, numbers or strings (≤4 KB);
//   - each value is one malloc'd blob in a fixed slot array; a set replaces the whole value (copy in), a get copies
//     it out; a set of nil deletes.
// Plain C. The store is touched only inside the mod's own entries, which run under its lock (bh_modlock.h, v0.6 A):
// it needs no lock of its own.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include "bh_mod.h"
#include "bh_sharedstore.h"

namespace bh {

static inline int shared_find(const SharedStore& st, const char* k, size_t kn) {
  if (!kn || kn > kSharedKeyMax) return -1;
  for (int i = 0; i < kSharedMaxKeys; i++)
    if (st.s[i].klen == kn && !memcmp(st.s[i].key, k, kn)) return i;
  return -1;
}

static inline void shared_drop(SharedStore& st, Mod& m, int i) {
  SharedSlot& s = st.s[i];
  if (!s.klen) return;
  size_t b = s.klen + s.blen;
  st.bytes -= b;
  m.mem.total.fetch_sub(b);
  free(s.blob);
  s = {};
  st.nkeys--;
}

static inline void shared_free(SharedStore& st, Mod& m) {
  for (int i = 0; i < kSharedMaxKeys; i++) shared_drop(st, m, i);
}

// Puts key = blob (already built, malloc'd; taken over on success). why: the refusal.
static bool shared_put(SharedStore& st, Mod& m, const char* k, size_t kn, uint8_t* blob, uint32_t blen,
                       const char** why) {
  if (!kn || kn > kSharedKeyMax) {
    *why = "keys are 1-64 bytes";
    return false;
  }
  int i = shared_find(st, k, kn);
  size_t old = i >= 0 ? st.s[i].klen + st.s[i].blen : 0, add = kn + blen;
  if (i < 0 && st.nkeys >= kSharedMaxKeys) {
    *why = "more than 256 keys";
    return false;
  }
  if (st.bytes - old + add > kSharedMaxBytes) {
    *why = "over 256 KB";
    return false;
  }
  size_t total = m.mem.total.load();
  if (add > old && total + (add - old) > m.mem.cap) {
    *why = "the mod's 16 MB is full";
    return false;
  }
  if (i >= 0) {
    shared_drop(st, m, i);
  } else {
    for (i = 0; st.s[i].klen; i++) {}
  }
  SharedSlot& s = st.s[i];
  memcpy(s.key, k, kn);
  s.klen = (uint8_t)kn;
  s.blob = blob;
  s.blen = blen;
  st.bytes += add;
  st.nkeys++;
  m.mem.total.fetch_add(add);
  return true;
}

// --- blob building (bounded: the caller checks sizes before) -------------------------------------------------------
struct SBuf {
  uint8_t* p;
  uint32_t n, cap;
  bool ok;
};
static inline void sb_put(SBuf& b, const void* d, size_t k) {
  if (!b.ok || b.n + k > b.cap) {
    b.ok = false;
    return;
  }
  memcpy(b.p + b.n, d, k);
  b.n += (uint32_t)k;
}
static inline void sb_tag(SBuf& b, SharedTag t) { sb_put(b, &t, 1); }
static inline void sb_int(SBuf& b, int64_t v) {
  sb_tag(b, SV_INT);
  sb_put(b, &v, 8);
}
static inline void sb_num(SBuf& b, double v) {
  sb_tag(b, SV_NUM);
  sb_put(b, &v, 8);
}
static inline void sb_str(SBuf& b, const char* s, uint32_t n) {
  sb_tag(b, SV_STR);
  sb_put(b, &n, 4);
  sb_put(b, s, n);
}

// Reading a blob back: one tagged value at *at (bounds-checked against the blob's length)
struct SVal {
  SharedTag t;
  int64_t i;
  double d;
  const char* s;
  uint32_t n;   // a string's length, a table's count
};
static inline bool sv_read(const uint8_t* b, uint32_t len, uint32_t* at, SVal* v) {
  if (*at >= len) return false;
  v->t = (SharedTag)b[(*at)++];
  switch (v->t) {
    case SV_FALSE:
    case SV_TRUE: return true;
    case SV_INT:
      if (len - *at < 8) return false;
      memcpy(&v->i, b + *at, 8);
      *at += 8;
      return true;
    case SV_NUM:
      if (len - *at < 8) return false;
      memcpy(&v->d, b + *at, 8);
      *at += 8;
      return true;
    case SV_STR:
    case SV_TABLE:
      if (len - *at < 4) return false;
      memcpy(&v->n, b + *at, 4);
      *at += 4;
      if (v->t == SV_STR) {
        if (len - *at < v->n) return false;
        v->s = (const char*)b + *at;
        *at += v->n;
      }
      return true;
    default: return false;
  }
}

}  // namespace bh
