// bh_wasminject.h: the AOT tier's gas (WASM_LOADTIME_COMPILE.md C2; a first form of §3.2's injection pass, for the
// compiled tier only: wasm3 keeps its built-in gas, as §9's B3 numbers suggest).
//
// Input: a module wasm_precheck (bh_wasmcheck.h) accepted, so strict WebAssembly 1.0 with every body well formed.
// Output (malloc'd): the same module with
//   - one more defined global, mutable i64 = 0, exported as "__hod_gas" (the engine sets it to the entry's budget in
//     gas units before each call and reads what is left after; host functions subtract their work from it);
//   - a charge at each function's entry and at the head of each loop: `gas -= cost; if (gas < 0) unreachable`, where
//     cost = kInjectUnitsPerOp x the instructions of that region (the entry's: the body outside its loops; a loop's:
//     its body outside nested loops). Both arms of an `if` count, so a region's charge is an upper bound for one pass.
// Every path that runs again (a loop iteration, a call, a recursion) passes a charge of at least one op, so the gas
// ends any entry. Branch depths are relative and the inserted `if ... end` is closed in place, so no branch changes.
// Gas is in the engine's units (bh_wasm.h kWasmUnitsPerInstr per op, the per-frame budget's op count).
// The key (FNV-1a 64 of the output) names the dev .aot made from exactly these bytes (wamr/hodwasmprep.cpp).
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include "bh_wasmcheck.h"

namespace bh {

static const uint64_t kInjectUnitsPerOp = 50;   // (= bh_wasm.h kWasmUnitsPerInstr)
static const char kInjectGasExport[] = "__hod_gas";

struct WiBuf {
  uint8_t* p = nullptr;
  size_t n = 0, cap = 0;
  bool bad = false;
};
static bool wi_put(WiBuf& b, const void* s, size_t n) {
  if (b.bad) return false;
  if (b.n + n > b.cap) {
    size_t c = b.cap ? b.cap * 2 : 4096;
    while (c < b.n + n) c *= 2;
    uint8_t* q = (uint8_t*)realloc(b.p, c);
    if (!q) return !(b.bad = true);
    b.p = q, b.cap = c;
  }
  if (n) memcpy(b.p + b.n, s, n);
  b.n += n;
  return true;
}
static bool wi_byte(WiBuf& b, uint8_t v) { return wi_put(b, &v, 1); }
static bool wi_uleb(WiBuf& b, uint64_t v) {
  do {
    uint8_t c = v & 0x7F;
    v >>= 7;
    if (v) c |= 0x80;
    if (!wi_byte(b, c)) return false;
  } while (v);
  return true;
}
static bool wi_sleb(WiBuf& b, int64_t v) {
  for (;;) {
    uint8_t c = v & 0x7F;
    v >>= 7;   // (arithmetic)
    bool done = (v == 0 && !(c & 0x40)) || (v == -1 && (c & 0x40));
    if (!done) c |= 0x80;
    if (!wi_byte(b, c)) return false;
    if (done) return true;
  }
}

static uint64_t wi_fnv64(const uint8_t* p, size_t n) {
  uint64_t h = 0xcbf29ce484222325ull;
  for (size_t i = 0; i < n; i++) h = (h ^ p[i]) * 0x100000001b3ull;
  return h;
}

// `gas -= cost; if (gas < 0) unreachable`
static bool wi_charge(WiBuf& o, uint32_t g, uint64_t ops) {
  int64_t cost = (int64_t)((ops ? ops : 1) * kInjectUnitsPerOp);
  wi_byte(o, 0x23), wi_uleb(o, g);                 // global.get g
  wi_byte(o, 0x42), wi_sleb(o, cost);              // i64.const cost
  wi_byte(o, 0x7D);                                // i64.sub
  wi_byte(o, 0x24), wi_uleb(o, g);                 // global.set g
  wi_byte(o, 0x23), wi_uleb(o, g);                 // global.get g
  wi_byte(o, 0x42), wi_byte(o, 0x00);              // i64.const 0
  wi_byte(o, 0x53);                                // i64.lt_s
  wi_byte(o, 0x04), wi_byte(o, 0x40);              // if
  wi_byte(o, 0x00);                                // unreachable
  return wi_byte(o, 0x0B);                         // end
}

// Steps over one instruction's immediates (the stream is already validated: wasm_precheck)
static bool wi_skip_imm(WasmReader& r, uint8_t op) {
  uint32_t u;
  uint8_t t;
  switch (op) {
    case 0x02: case 0x03: case 0x04: return wr_byte(r, &t);
    case 0x0C: case 0x0D: case 0x10: case 0x20: case 0x21: case 0x22: case 0x23: case 0x24: return wr_uleb(r, &u);
    case 0x0E: {
      uint32_t n;
      if (!wr_uleb(r, &n)) return false;
      for (uint32_t i = 0; i <= n; i++)
        if (!wr_uleb(r, &u)) return false;
      return true;
    }
    case 0x11: return wr_uleb(r, &u) && wr_byte(r, &t);
    case 0x3F: case 0x40: return wr_byte(r, &t);
    case 0x41: return wr_sleb(r, 32);
    case 0x42: return wr_sleb(r, 64);
    case 0x43: return wr_skip(r, 4);
    case 0x44: return wr_skip(r, 8);
    default:
      if (op >= 0x28 && op <= 0x3E) return wr_uleb(r, &u) && wr_uleb(r, &u);
      return true;
  }
}

// One body (after its size): locals copied, charges inserted. Two passes: the region costs, then the copy.
static bool wi_body(WasmReader r, const uint8_t* end, uint32_t g, WiBuf& o) {
  const uint8_t* loc0 = r.p;
  uint32_t groups, n;
  uint8_t t;
  if (!wr_uleb(r, &groups)) return false;
  for (uint32_t i = 0; i < groups; i++)
    if (!wr_uleb(r, &n) || !wr_byte(r, &t)) return false;
  const uint8_t* code0 = r.p;
  // pass 1: ops per region, in the order the regions open (0 = the entry)
  size_t bytes = (size_t)(end - code0);
  const int kMaxRegions = bytes / 2 + 2 < 65536 ? (int)(bytes / 2 + 2) : 65536;   // (a loop is 2 bytes or more)
  uint32_t* cost = (uint32_t*)calloc((size_t)kMaxRegions, sizeof(uint32_t));
  uint16_t* stack = (uint16_t*)malloc((kWasmMaxDepth + 2) * sizeof(uint16_t) * 2);   // (region, is a loop)
  if (!cost || !stack) return free(cost), free(stack), false;
  int nreg = 1, sp = 0;
  bool ok = true;
  stack[0] = 0, stack[1] = 0;
  while (ok && r.p < end) {
    uint8_t op;
    if (!wr_byte(r, &op) || !wi_skip_imm(r, op)) { ok = false; break; }
    uint16_t cur = stack[sp * 2];
    cost[cur]++;
    if (op == 0x02 || op == 0x03 || op == 0x04) {
      if (sp + 1 > (int)kWasmMaxDepth) { ok = false; break; }
      sp++;
      if (op == 0x03) {
        if (nreg >= kMaxRegions) { ok = false; break; }
        stack[sp * 2] = (uint16_t)nreg++, stack[sp * 2 + 1] = 1;
      } else {
        stack[sp * 2] = cur, stack[sp * 2 + 1] = 0;
      }
    } else if (op == 0x0B) {
      if (sp == 0) break;   // (the function's end)
      sp--;
    }
  }
  // pass 2: copy with the charges
  if (ok) {
    wi_put(o, loc0, (size_t)(code0 - loc0));
    wi_charge(o, g, cost[0]);
    WasmReader c{code0, end, nullptr};
    int reg = 1;
    while (c.p < end) {
      const uint8_t* at = c.p;
      uint8_t op;
      if (!wr_byte(c, &op) || !wi_skip_imm(c, op)) { ok = false; break; }
      wi_put(o, at, (size_t)(c.p - at));
      if (op == 0x03) wi_charge(o, g, cost[reg++]);
    }
  }
  free(cost), free(stack);
  return ok && !o.bad;
}

// Writes a section (id, then its size and payload)
static bool wi_section(WiBuf& o, uint8_t id, const WiBuf& payload) {
  return wi_byte(o, id) && wi_uleb(o, payload.n) && wi_put(o, payload.p, payload.n);
}

// The injected module (malloc'd, *out_len) or null with *why
static uint8_t* wasm_inject_gas(const uint8_t* bytes, uint32_t len, uint32_t* out_len, const char** why) {
  *why = nullptr;
  if (len < 8) return *why = "truncated", nullptr;
  WasmReader r{bytes + 8, bytes + len, nullptr};
  uint32_t imp_globals = 0, def_globals = 0;
  bool have_global = false, have_export = false;
  // pass A: the global index the new global gets
  {
    WasmReader s = r;
    while (s.p < s.end) {
      uint8_t id;
      uint32_t size;
      if (!wr_byte(s, &id) || !wr_uleb(s, &size)) return *why = "bad section", nullptr;
      WasmReader b{s.p, s.p + size, nullptr};
      if (id == 2) {
        uint32_t n;
        wr_uleb(b, &n);
        for (uint32_t i = 0; i < n; i++) {
          const uint8_t* nm;
          uint32_t nl;
          uint8_t kind, t;
          uint32_t u;
          wr_name(b, &nm, &nl), wr_name(b, &nm, &nl), wr_byte(b, &kind);
          if (kind == 0) wr_uleb(b, &u);
          else if (kind == 3) imp_globals++, wr_byte(b, &t), wr_byte(b, &t);
          else return *why = "an import other than a function or global", nullptr;   // (precheck: hod functions)
        }
      } else if (id == 6) {
        have_global = true;
        wr_uleb(b, &def_globals);
      } else if (id == 7) {
        have_export = true;
        uint32_t n;
        wr_uleb(b, &n);
        for (uint32_t i = 0; i < n; i++) {
          const uint8_t* nm;
          uint32_t nl, u;
          uint8_t kind;
          if (!wr_name(b, &nm, &nl) || !wr_byte(b, &kind) || !wr_uleb(b, &u)) return *why = "bad export", nullptr;
          if (nl == sizeof kInjectGasExport - 1 && !memcmp(nm, kInjectGasExport, nl))
            return *why = "the module exports __hod_gas (reserved)", nullptr;
        }
      }
      if (b.why) return *why = b.why, nullptr;
      s.p += size;
    }
  }
  uint32_t g = imp_globals + def_globals;
  WiBuf o;
  wi_put(o, bytes, 8);
  auto emit_global = [&](const uint8_t* body, uint32_t size) {   // (body: the old section's payload, or null)
    WiBuf p;
    uint32_t n = 0;
    WasmReader b{body, body + size, nullptr};
    if (body) wr_uleb(b, &n);
    wi_uleb(p, (uint64_t)n + 1);
    if (body) wi_put(p, b.p, (size_t)(b.end - b.p));
    const uint8_t add[] = {0x7E, 0x01, 0x42, 0x00, 0x0B};   // i64, mutable, i64.const 0, end
    wi_put(p, add, sizeof add);
    bool ok = !p.bad && wi_section(o, 6, p);
    free(p.p);
    return ok;
  };
  auto emit_export = [&](const uint8_t* body, uint32_t size) {
    WiBuf p;
    uint32_t n = 0;
    WasmReader b{body, body + size, nullptr};
    if (body) wr_uleb(b, &n);
    wi_uleb(p, (uint64_t)n + 1);
    if (body) wi_put(p, b.p, (size_t)(b.end - b.p));
    wi_uleb(p, sizeof kInjectGasExport - 1), wi_put(p, kInjectGasExport, sizeof kInjectGasExport - 1);
    wi_byte(p, 0x03), wi_uleb(p, g);
    bool ok = !p.bad && wi_section(o, 7, p);
    free(p.p);
    return ok;
  };
  bool did_global = false, did_export = false, ok = true;
  while (ok && r.p < r.end) {
    uint8_t id;
    uint32_t size;
    wr_byte(r, &id), wr_uleb(r, &size);
    const uint8_t* body = r.p;
    if (id != 0) {   // (the new sections go before the first section that must follow them)
      if (!did_global && !have_global && id > 6) ok = ok && emit_global(nullptr, 0), did_global = true;
      if (!did_export && !have_export && id > 7) ok = ok && emit_export(nullptr, 0), did_export = true;
    }
    if (id == 6) ok = ok && emit_global(body, size), did_global = true;
    else if (id == 7) ok = ok && emit_export(body, size), did_export = true;
    else if (id == 10) {
      WasmReader b{body, body + size, nullptr};
      uint32_t n;
      WiBuf p;
      wr_uleb(b, &n);
      wi_uleb(p, n);
      for (uint32_t i = 0; ok && i < n; i++) {
        uint32_t bs;
        if (!wr_uleb(b, &bs) || (uint32_t)(b.end - b.p) < bs) { ok = false; break; }
        WiBuf f;
        ok = wi_body(WasmReader{b.p, b.p + bs, nullptr}, b.p + bs, g, f);
        if (ok) ok = wi_uleb(p, f.n) && wi_put(p, f.p, f.n);
        free(f.p);
        b.p += bs;
      }
      ok = ok && !p.bad && wi_section(o, 10, p);
      free(p.p);
    } else {
      ok = ok && wi_byte(o, id) && wi_uleb(o, size) && wi_put(o, body, size);
    }
    r.p = body + size;
  }
  if (ok && !did_global) ok = emit_global(nullptr, 0);
  if (ok && !did_export) ok = emit_export(nullptr, 0);
  if (!ok || o.bad) {
    free(o.p);
    *why = "the gas pass failed (out of memory or a malformed body)";
    return nullptr;
  }
  *out_len = (uint32_t)o.n;
  return o.p;
}

}  // namespace bh
