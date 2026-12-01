// bh_sharedstore.h: the hod.shared store's record, kept in the Mod (bh_mod.h); its functions are in bh_shared.h.
#pragma once
#include <cstddef>
#include <cstdint>

namespace bh {

static const int kSharedMaxKeys = 256;
static const size_t kSharedMaxBytes = 256u << 10;
static const size_t kSharedKeyMax = 64;
static const size_t kSharedStrMax = 4096;
static const int kSharedTableMax = 256;

// Value types in a blob: a scalar is one tagged value; a table is SV_TABLE, a uint32 count, then (key, value) pairs,
// each a tagged value (keys: SV_INT or SV_STR)
enum SharedTag : uint8_t { SV_FALSE = 1, SV_TRUE, SV_INT, SV_NUM, SV_STR, SV_TABLE };

struct SharedSlot {
  char key[kSharedKeyMax];
  uint8_t klen;       // 0: free
  uint8_t* blob;
  uint32_t blen;
};

struct SharedStore {
  SharedSlot s[kSharedMaxKeys];
  size_t bytes;       // keys + blobs
  int nkeys;
};

}  // namespace bh
