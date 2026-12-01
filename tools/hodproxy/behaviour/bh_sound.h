// bh_sound.h: sound cues and sound banks (SHIELD_ROD_BEHAVIOUR_PLAN.md part C), included by bh_api.h inside namespace
// bh after bh_bytes.h. Lua:
//   hod.sound_bank(xsb, xwb) -> true: a sound bank the proxy queues with every stage (the game's bank queue, as
//     shieldrod.h's ensure_sounds: once per audio queue, from the players' updates). Game paths
//     "data/sound/<name>.xsb" and "data/sound/<name>.xwb" (<name> [A-Za-z0-9_], 1-40 characters; e.g. files the Mod
//     Loader serves). Only while the mod loads; at most 4 per mod, 16 in all (two mods naming one bank share it).
//   hod.sound(cue, x, y) -> bool: the game plays cue (a loaded bank's cue name, [A-Za-z0-9_], 1-63 characters) at
//     world (x, y) now (82239218); false when the cue isn't loaded, outside a hook that runs game code on this worker,
//     or past 16 cues this frame for the mod.
// WASM: sound_bank(xsb ptr, n, xwb ptr, n) -> i32 1 / 0 (only in hod_init; a bad path traps), sound(cue ptr, n, f64 x,
//   f64 y) -> i32 1 played, 0 not (a bad cue name traps).
#pragma once
// (included by bh_api.h inside namespace bh)

static const int kMaxBanks = 16, kMaxModBanks = 4, kSoundsPerFrame = 16, kCueMax = 63;
struct SoundBank {
  char xsb[64], xwb[64];   // the game's paths: "D:\data\sound\<name>.xsb" (the bank queue adds no drive)
};
static SoundBank g_banks[kMaxBanks];
static std::atomic<int> g_nbanks{0};   // (filled while the mods load, before any hook runs; read by features.h)

static bool sound_name_ok(const char* s, size_t n, size_t max) {
  if (n < 1 || n > max) return false;
  for (size_t i = 0; i < n; i++) {
    char c = s[i];
    if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_')) return false;
  }
  return true;
}
// "data/sound/<name>.<ext>" -> "D:\data\sound\<name>.<ext>" (false: not that form)
static bool bank_path(const char* s, size_t n, const char* ext, char* out) {
  static const char kDir[] = "data/sound/";
  const size_t dn = sizeof kDir - 1;
  if (n < dn + 5 || memcmp(s, kDir, dn) || s[n - 4] != '.' || memcmp(s + n - 3, ext, 3)) return false;
  if (!sound_name_ok(s + dn, n - dn - 4, 40)) return false;
  snprintf(out, 64, "D:\\data\\sound\\%.*s", (int)(n - dn), s + dn);
  return true;
}
// Registers a bank for mod m (load only). why: the refusal
static bool sound_bank_add(Mod& m, const char* xsb, size_t xn, const char* xwb, size_t wn, const char** why) {
  SoundBank nb;
  if (!bank_path(xsb, xn, "xsb", nb.xsb) || !bank_path(xwb, wn, "xwb", nb.xwb))
    return *why = "the paths must be data/sound/<name>.xsb and data/sound/<name>.xwb ([A-Za-z0-9_], 1-40)", false;
  if (!m.loading) return *why = "only while the mod loads", false;
  if (m.nbanks >= kMaxModBanks) return *why = "at most 4 banks per mod", false;
  int n = g_nbanks.load();
  for (int i = 0; i < n; i++)
    if (!strcmp(g_banks[i].xsb, nb.xsb) && !strcmp(g_banks[i].xwb, nb.xwb)) return m.nbanks++, true;
  if (n >= kMaxBanks) return *why = "16 banks in all are already asked for", false;
  g_banks[n] = nb;
  g_nbanks.store(n + 1);
  m.nbanks++;
  return true;
}
// hod.sound's phase 2: the per-frame count, then the game's call
static bool sound_now(Mod& m, const char* cue, size_t n, double x, double y) {
  if (!std::isfinite(x) || !std::isfinite(y) || std::fabs(x) > 2e9 || std::fabs(y) > 2e9) return false;
  uint32_t f = g_frame_no.load(std::memory_order_relaxed);
  if (m.sound_frame != f) m.sound_frame = f, m.sound_n = 0;
  if (m.sound_n >= kSoundsPerFrame) return false;
  char c[kCueMax + 1];
  memcpy(c, cue, n);
  c[n] = 0;
  int r = game_sound(c, x, y);
  if (r >= 0) m.sound_n++;   // (a call made, played or not)
  return r == 1;
}

static int api_sound_bank(lua_State* L) {
  size_t xn = 0, wn = 0;
  const char* xsb = luaL_checklstring(L, 1, &xn);
  const char* xwb = luaL_checklstring(L, 2, &wn);
  const char* why = nullptr;
  if (!sound_bank_add(*lm_of(L)->mod, xsb, xn, xwb, wn, &why)) return luaL_error(L, "hod.sound_bank: %s", why);
  lua_pushboolean(L, 1);
  return 1;
}
static int api_sound(lua_State* L) {
  size_t n = 0;
  const char* cue = luaL_checklstring(L, 1, &n);
  int nx = 0, ny = 0;
  double x = lua_tonumberx(L, 2, &nx), y = lua_tonumberx(L, 3, &ny);
  if (!sound_name_ok(cue, n, kCueMax)) return luaL_error(L, "hod.sound: the cue must be [A-Za-z0-9_], 1-63 characters");
  if (!nx || !ny) return luaL_error(L, "hod.sound: x and y must be numbers");
  lm_charge(L, kGameCallCost);
  lua_pushboolean(L, sound_now(*lm_of(L)->mod, cue, n, x, y));
  return 1;
}

m3ApiRawFunction(wapi_sound_bank) {
  m3ApiReturnType(int32_t);
  m3ApiGetArgMem(const char*, xsb);
  m3ApiGetArg(int32_t, xn);
  m3ApiGetArgMem(const char*, xwb);
  m3ApiGetArg(int32_t, wn);
  if (xn < 0 || xn > 64 || wn < 0 || wn > 64) m3ApiTrap("hod.sound_bank: a path over 64 bytes");
  m3ApiCheckMem(xsb, (size_t)xn);
  m3ApiCheckMem(xwb, (size_t)wn);
  const char* why = nullptr;
  Mod& m = *((WasmMod*)m3_GetUserData(runtime))->mod;
  char tmp[64];
  if (!bank_path(xsb, (size_t)xn, "xsb", tmp) || !bank_path(xwb, (size_t)wn, "xwb", tmp))
    m3ApiTrap("hod.sound_bank: the paths must be data/sound/<name>.xsb and .xwb");
  m3ApiReturn(sound_bank_add(m, xsb, (size_t)xn, xwb, (size_t)wn, &why) ? 1 : 0);
}
m3ApiRawFunction(wapi_sound) {
  m3ApiReturnType(int32_t);
  m3ApiGetArgMem(const char*, cue);
  m3ApiGetArg(int32_t, n);
  m3ApiGetArg(double, x);
  m3ApiGetArg(double, y);
  if (n < 0 || n > kCueMax) m3ApiTrap("hod.sound: the cue must be [A-Za-z0-9_], 1-63 characters");
  m3ApiCheckMem(cue, (size_t)n);
  if (!sound_name_ok(cue, (size_t)n, kCueMax)) m3ApiTrap("hod.sound: the cue must be [A-Za-z0-9_], 1-63 characters");
  if (!wm_pay(runtime, kGameCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  m3ApiReturn(sound_now(*((WasmMod*)m3_GetUserData(runtime))->mod, cue, (size_t)n, x, y) ? 1 : 0);
}
