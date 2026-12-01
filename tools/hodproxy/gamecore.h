// gamecore.h: guest memory and object helpers, the settings reader, base-game addresses the engine and the ports share
// (audit A1, 2026-12-01: moved here unchanged from glyphs.h; the engine says gc::, the ports keep their names by
// using-declarations). Base-game facts only: no mod's ids, numbers or files.
// Needs the includer's reg() and logf() and hub::data_path (hodproxy.cpp, features.h's includes).
#pragma once

#include <cmath>
#include <cstdio>
#include <string>

#include "hubcore.h"   // (its SEH guest helpers)

namespace gc {

// ---- guest memory and objects (hubcore.h's raw accesses under SEH: a bad pointer reads as 0 and is not written,
// never faults; no VirtualQuery per access, which costs about 250 us in the game: the art's 30 draws a frame took 80 ms)
static uint32_t rd(uint8_t* b, uint32_t a) { return hubcore::rd(b, a); }
static float rdf(uint8_t* b, uint32_t a) { return hubcore::rdf(b, a); }
static void wrf(uint8_t* b, uint32_t a, float f) { hubcore::wrf(b, a, f); }
static void wr(uint8_t* b, uint32_t a, uint32_t v) { hubcore::wr(b, a, v); }
static bool gcopy(uint8_t* b, uint32_t dst, uint32_t src, uint32_t n) { return hubcore::gcopy(b, dst, src, n); }
static uint64_t& r(void* ctx, int n) { return reg(ctx, n); }
static double& f1(void* ctx) { return *(double*)((uint8_t*)ctx + 0x158); }
static uint64_t lr(void* ctx) { return *(uint64_t*)((uint8_t*)ctx + 0x100); }

constexpr uint32_t kEntityManager = 0x8291D9F0;
constexpr uint32_t kLauncherReturn = 0x8246FC40;   // (the hand-item launcher's return address into a skill cast)
constexpr uint32_t kFnSpellPower = 0x82533878, kFnRecover = 0x8244E268, kFnAddMastery = 0x8245D008,
                   kFnLocalPlayer = 0x8245CCE8;

static uint32_t entity_of(uint8_t* b, uint32_t handle) {   // handle -> object (the entity manager's table)
  uint32_t m = rd(b, kEntityManager);
  if (!m || !handle) return 0;
  uint32_t table = rd(b, m + 0xAC), end = rd(b, m + 0xB0), off = (handle & 0xFFFF) << 4;
  if (!table || end < table || end - table > 65536 * 16 || end - table < 16 || off > end - table - 16) return 0;
  return rd(b, table + off) == handle ? rd(b, table + off + 4) : 0;
}
static uint32_t player_of(uint8_t* b, uint32_t owner) { return owner && (rd(b, owner + 8) & 2) ? rd(b, owner + 0x924) : 0; }
static bool local(uint8_t* b, uint32_t owner) { return rd(b, owner + 0x930) == 1; }
static uint32_t stats_of(uint8_t* b, uint32_t owner) {
  uint32_t p = player_of(b, owner);
  return p ? rd(b, p + 88) : 0;
}
static bool alive(uint8_t* b, uint32_t owner) {   // HP > 0 (stats +308 is not death: Dana found it cut buffs short)
  uint32_t s = stats_of(b, owner);
  return s && rdf(b, s + 4) > 0;
}
static float max_hp(uint8_t* b, uint32_t s) { return rdf(b, s + 16) + rdf(b, s + 28); }

// ---- settings: "key value" lines from <data>\<id>\<id>.txt
struct Settings {
  bool loaded, ok;
  double v[64];   // (up to 64 keys: familiars.h has about 45)
  bool have[64];
};
// a settings number: [+-]digits[.digits] with a decimal point whatever the process locale says (no CRT locale code);
// *end is set past it. false for anything else (no exponent, no hex, no inf/nan)
static bool parse_number(const char* p, double* out, const char** end) {
  bool neg = *p == '-';
  if (*p == '+' || *p == '-') p++;
  double v = 0, scale = 1;
  int digits = 0;
  for (; *p >= '0' && *p <= '9' && digits < 18; p++, digits++) v = v * 10 + (*p - '0');
  if (*p == '.')
    for (p++; *p >= '0' && *p <= '9' && digits < 18; p++, digits++) v += (*p - '0') * (scale /= 10);
  if (!digits || (*p >= '0' && *p <= '9')) return false;   // (no digits, or too many)
  *out = neg ? -v : v;
  *end = p;
  return true;
}
static bool read_settings(const char* id, const char* const* keys, int nkeys, Settings& s) {
  std::wstring dir = hub::data_path(id);
  if (dir.empty()) return logf("%s: no settings (HOD_FEATURE_DATA not given): the feature does nothing", id), false;
  std::wstring file = dir + L"\\";
  for (const char* q = id; *q; q++) file += (wchar_t)(unsigned char)*q;
  file += L".txt";
  FILE* f = _wfopen(file.c_str(), L"rb");
  if (!f) return logf("%s: no settings file %s.txt: the feature does nothing", id, id), false;
  char line[512];
  for (bool first = true; fgets(line, sizeof line, f); first = false) {
    char key[64];
    double val = 0;
    int n = 0;
    const char* q = nullptr;
    const char* p = line + (first && !memcmp(line, "\xEF\xBB\xBF", 3) ? 3 : 0);   // (a UTF-8 BOM)
    while (*p == ' ' || *p == '\t') p++;
    if (*p == '#' || !*p || *p == '\r' || *p == '\n') continue;
    bool ok = sscanf(p, "%63s %n", key, &n) == 1 && n > 0 && parse_number(p + n, &val, &q);
    while (ok && (*q == ' ' || *q == '\t' || *q == '\r' || *q == '\n')) q++;
    if (!ok || *q) {   // (not "key number", or something after the number)
      logf("%s: settings line \"%.40s\" is not \"key number\" (ignored)", id, p);
      continue;
    }
    bool known = false;
    for (int i = 0; i < nkeys && i < 64; i++)
      if (!strcmp(key, keys[i])) {
        s.v[i] = val;
        s.have[i] = std::isfinite(val);
        known = true;
      }
    if (!known) logf("%s: settings key %s is not known here (ignored)", id, key);
  }
  fclose(f);
  return true;
}
static bool need(const char* id, const Settings& s, const char* const* keys, int i, double lo, double hi, bool whole = false) {
  if (s.have[i] && s.v[i] >= lo && s.v[i] <= hi && (!whole || s.v[i] == std::floor(s.v[i]))) return true;
  logf("%s: settings key %s is missing or not %s in %g..%g: the feature does nothing", id, keys[i],
       whole ? "a whole number" : "a number", lo, hi);
  return false;
}
static double opt(const char* id, const Settings& s, const char* const* keys, int i, double lo, double hi, double dflt,
                  bool whole = false) {
  if (!s.have[i]) return dflt;
  if (s.v[i] >= lo && s.v[i] <= hi && (!whole || s.v[i] == std::floor(s.v[i]))) return s.v[i];
  logf("%s: settings key %s is not %s in %g..%g: its default is used", id, keys[i], whole ? "a whole number" : "a number",
       lo, hi);
  return dflt;
}

static bool facing_left(uint8_t* b, uint32_t owner) {   // (player +0x250 == 1; the body's mirror flag lags a frame)
  uint32_t p = player_of(b, owner);
  return p && rd(b, p + 0x250) == 1;
}

// the frame count of a sprite file on disk (sections at 0x24: the frames section is the 4th; its first u16 the count), 0
// when it isn't a sprite file
static uint32_t opd_frames(const std::wstring& host) {
  FILE* f = _wfopen(host.c_str(), L"rb");
  if (!f) return 0;
  uint8_t h[0x50];
  uint32_t frames = 0;
  if (fread(h, 1, sizeof h, f) == sizeof h) {
    auto be16 = [&](int o) { return (uint32_t)(h[o] << 8 | h[o + 1]); };
    auto be32 = [&](int o) { return (uint32_t)h[o] << 24 | (uint32_t)h[o + 1] << 16 | (uint32_t)h[o + 2] << 8 | h[o + 3]; };
    uint32_t nsec = be16(0x18), off = be32(0x24 + 8 * 3), size = be32(0x24 + 8 * 3 + 4), total = be32(0x20);
    uint8_t c[2];
    if (nsec >= 5 && nsec <= 16 && size >= 16 && off >= 0x24 + 8 * nsec && off <= total && size <= total - off &&
        fseek(f, (long)off, SEEK_SET) == 0 && fread(c, 1, 2, f) == 2)
      frames = (uint32_t)(c[0] << 8 | c[1]);
  }
  fclose(f);
  return frames;
}

}  // namespace gc
