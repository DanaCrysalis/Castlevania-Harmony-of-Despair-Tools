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
//   hod.music(cue) -> true / false / nil (music zones, 2026-12-02; docs/research/MUSIC_SWITCH.md): this machine's music
//     switches to the track whose cue is `cue` (any track the game has: a stage's, a boss's, a music pack's), with the
//     game's own switch 82599F08 (the old cue fades out, the new track's bank loads, its cue plays). true: switching,
//     or that track is already playing (then nothing happens: no restart); false: the game has no track of that name;
//     nil: not now (the stage's music hasn't begun, a jingle plays, a switch is still under way, outside a hook that
//     runs game code on this worker, or past 4 calls this frame for the mod): ask again later. Each machine plays its
//     own music: a call changes only this machine's.
//   hod.music_now() -> cue or nil: the track playing (or being switched to) on this machine.
//   hod.stage() -> name or nil: the stage running (e.g. "stage31_99"), nil between stages.
// WASM: music(cue ptr, n) -> i32 1 / 0 / -1 (as true / false / nil; a bad cue name traps); music_now(dst, cap) and
//   stage(dst, cap) -> i32 the name's length (0 none; written only when it fits cap).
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
// Registers a bank for mod m (load only). why: the refusal. count false (a host character's select_voice, one of the
// mod's own asset banks): not one of the mod's 4 hod.sound_bank calls
static bool sound_bank_add(Mod& m, const char* xsb, size_t xn, const char* xwb, size_t wn, const char** why,
                           bool count = true) {
  SoundBank nb;
  if (!bank_path(xsb, xn, "xsb", nb.xsb) || !bank_path(xwb, wn, "xwb", nb.xwb))
    return *why = "the paths must be data/sound/<name>.xsb and data/sound/<name>.xwb ([A-Za-z0-9_], 1-40)", false;
  if (!m.loading) return *why = "only while the mod loads", false;
  if (count && m.nbanks >= kMaxModBanks) return *why = "at most 4 banks per mod", false;
  int n = g_nbanks.load();
  for (int i = 0; i < n; i++)
    if (!strcmp(g_banks[i].xsb, nb.xsb) && !strcmp(g_banks[i].xwb, nb.xwb)) return m.nbanks += count, true;
  if (n >= kMaxBanks) return *why = "16 banks in all are already asked for", false;
  g_banks[n] = nb;
  g_nbanks.store(n + 1);
  m.nbanks += count;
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

// ---- hod.music, hod.music_now, hod.stage (music zones)
static const int kMusicPerFrame = 4;
static int music_now_call(Mod& m, const char* cue, size_t n) {   // 1 / 0 / -1 as GameBridge::music
  uint32_t f = g_frame_no.load(std::memory_order_relaxed);
  if (m.music_frame != f) m.music_frame = f, m.music_n = 0;
  if (m.music_n >= kMusicPerFrame) return -1;
  char c[kCueMax + 1];
  memcpy(c, cue, n);
  c[n] = 0;
  int r = game_music(c);
  if (r > -2) m.music_n++;   // (a call made, whatever it answered)
  return r < 0 ? -1 : r;
}
static int api_music(lua_State* L) {
  size_t n = 0;
  const char* cue = luaL_checklstring(L, 1, &n);
  if (!sound_name_ok(cue, n, kCueMax)) return luaL_error(L, "hod.music: the cue must be [A-Za-z0-9_], 1-63 characters");
  lm_charge(L, kGameCallCost);
  int r = music_now_call(*lm_of(L)->mod, cue, n);
  if (r < 0) lua_pushnil(L);
  else lua_pushboolean(L, r == 1);
  return 1;
}
static int api_music_now(lua_State* L) {
  lm_charge(L, kGetCost);
  char c[kCueMax + 1];
  if (game_music_now(c, sizeof c)) lua_pushstring(L, c);
  else lua_pushnil(L);
  return 1;
}
static int api_stage(lua_State* L) {
  lm_charge(L, kGetCost);
  char c[64];
  if (game_stage_name(c, sizeof c)) lua_pushstring(L, c);
  else lua_pushnil(L);
  return 1;
}
m3ApiRawFunction(wapi_music) {
  m3ApiReturnType(int32_t);
  m3ApiGetArgMem(const char*, cue);
  m3ApiGetArg(int32_t, n);
  if (n < 0 || n > kCueMax) m3ApiTrap("hod.music: the cue must be [A-Za-z0-9_], 1-63 characters");
  m3ApiCheckMem(cue, (size_t)n);
  if (!sound_name_ok(cue, (size_t)n, kCueMax)) m3ApiTrap("hod.music: the cue must be [A-Za-z0-9_], 1-63 characters");
  if (!wm_pay(runtime, kGameCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  m3ApiReturn(music_now_call(*((WasmMod*)m3_GetUserData(runtime))->mod, cue, (size_t)n));
}
// (music_now / stage: the name's length; written into dst only when it fits cap)
#define BH_NAME_OUT(what, fn)                                         m3ApiReturnType(int32_t);                                           m3ApiGetArgMem(char*, dst);                                         m3ApiGetArg(int32_t, cap);                                          if (cap < 0) m3ApiTrap(what ": negative buffer length");            m3ApiCheckMem(dst, (size_t)cap);                                    if (!wm_pay(runtime, kGetCost)) m3ApiTrap(wm_pay_trap(runtime));    char c[64];                                                         if (!fn(c, sizeof c)) m3ApiReturn(0);                               size_t len = strlen(c);                                             if (len <= (size_t)cap) memcpy(dst, c, len);                        m3ApiReturn((int32_t)len)
m3ApiRawFunction(wapi_music_now) { BH_NAME_OUT("hod.music_now", game_music_now); }
m3ApiRawFunction(wapi_stage) { BH_NAME_OUT("hod.stage", game_stage_name); }
#undef BH_NAME_OUT
