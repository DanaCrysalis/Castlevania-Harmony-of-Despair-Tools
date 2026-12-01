// bh_inputsup.h: `hod.input.suppress` (spec §5.2; DSS: Nathan's DSS masks RB / Y / attack before the native update),
// included by bh_api.h inside namespace bh after bh_anchor.h. Lua:
//   hod.input.suppress(p, buttons, reads) -> true / false: for this machine's player p's next `reads` input reads
//     (1-3600; one per owner update, spec "Units"), the game-button bits in `buttons` (the input block's mask, as the
//     `input` event's words; 1-0xFFFFFFFF) are cleared from the held, pressed and released words, after the `input`
//     event's handlers (features.h behaviour_input), so the native update never sees them. A later call replaces it
//     (any mod; the latest call wins); buttons 0 or reads 0: released at once. false: a remote copy (its input comes
//     in packets) or the table is full (16 players). Ends when its reads are used, at stage start / end, when another
//     object takes p's address, or when its mod goes off.
// WASM: input_suppress(p, buttons, reads) -> i32 1 / 0 (buttons 0 or reads 0: release).
#pragma once
// (included by bh_api.h inside namespace bh, after bh_anchor.h)

static const int kSuppressPlayers = 16, kSuppressMaxReads = 3600;
struct SuppressEntry {
  uint32_t guest;   // (0 free)
  const Mod* mod;
  uint32_t mask;
  int32_t left;     // reads left
};
static SuppressEntry g_isup[kSuppressPlayers];
static SRWLOCK g_isup_lk = SRWLOCK_INIT;
static std::atomic<int> g_isup_n{0};

static bool isup_set(uint32_t guest, const Mod* mod, uint32_t mask, int32_t reads) {
  bool ok = true;
  AcquireSRWLockExclusive(&g_isup_lk);
  SuppressEntry* e = nullptr;
  for (SuppressEntry& s : g_isup)
    if (s.guest == guest) e = &s;
  if (!mask || reads <= 0) {
    if (e) e->guest = 0, g_isup_n.fetch_sub(1);
  } else {
    for (int i = 0; i < kSuppressPlayers && !e; i++)
      if (!g_isup[i].guest) e = &g_isup[i], g_isup_n.fetch_add(1);
    for (int i = 0; i < kSuppressPlayers && !e; i++)   // (full: a mask of a mod that is off never applies again)
      if (g_isup[i].mod->off.load()) e = &g_isup[i];
    if (e) *e = {guest, mod, mask, reads};
    else ok = false;
  }
  ReleaseSRWLockExclusive(&g_isup_lk);
  return ok;
}
static void isup_clear(uint32_t guest = 0, const Mod* mod = nullptr) {
  if (!g_isup_n.load(std::memory_order_relaxed)) return;
  AcquireSRWLockExclusive(&g_isup_lk);
  for (SuppressEntry& s : g_isup)
    if (s.guest && (mod ? s.mod == mod : !guest || s.guest == guest)) s.guest = 0, g_isup_n.fetch_sub(1);
  ReleaseSRWLockExclusive(&g_isup_lk);
}
// The input read's (features.h behaviour_input): the mask to clear this read (0: none), one read used
static uint32_t isup_take(uint32_t guest) {
  if (!guest || !g_isup_n.load(std::memory_order_relaxed)) return 0;
  uint32_t mask = 0;
  AcquireSRWLockExclusive(&g_isup_lk);
  for (SuppressEntry& s : g_isup) {
    if (s.guest != guest) continue;
    if (s.mod->off.load() || s.left <= 0) {
      s.guest = 0, g_isup_n.fetch_sub(1);
      break;
    }
    mask = s.mask;
    if (--s.left <= 0) s.guest = 0, g_isup_n.fetch_sub(1);
    break;
  }
  ReleaseSRWLockExclusive(&g_isup_lk);
  return mask;
}

static bool isup_local(uint32_t g) {
  double local = 0;
  return g && game_field(g, PF_LOCAL, &local) && local != 0;
}
static int api_input_suppress(lua_State* L) {
  LuaMod* lm = lm_of(L);
  uint64_t h = lm_to_handle(L, 1, K_PLAYER);
  if (!h) return luaL_error(L, "hod.input.suppress: the first argument must be a player");
  int i1 = 0, i2 = 0;
  lua_Integer mask = lua_tointegerx(L, 2, &i1), reads = lua_tointegerx(L, 3, &i2);
  if (!i1 || mask < 0 || mask > 0xFFFFFFFFLL) return luaL_error(L, "hod.input.suppress: buttons must be a mask 0-0xFFFFFFFF");
  if (!i2 || reads < 0 || reads > kSuppressMaxReads)
    return luaL_error(L, "hod.input.suppress: reads must be a whole number 0-3600");
  lm_charge(L, kGetCost);
  uint32_t g = player_guest(h);
  bh_engine_enter(L);
  bool ok = isup_local(g) && isup_set(g, lm->mod, (uint32_t)mask, (int32_t)reads);
  bh_engine_leave(L);
  lua_pushboolean(L, ok);
  return 1;
}
m3ApiRawFunction(wapi_input_suppress) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wh);
  m3ApiGetArg(uint32_t, mask);
  m3ApiGetArg(int32_t, reads);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wh) m3ApiTrap("hod.input.suppress: the first argument must be a player");
  if (reads < 0 || reads > kSuppressMaxReads) m3ApiTrap("hod.input.suppress: reads must be 0-3600");
  if (!wm_pay(runtime, kGetCost)) m3ApiTrap(wm_pay_trap(runtime));
  uint64_t h = wg_player(wh);
  uint32_t g = h ? player_guest(h) : 0;
  m3ApiReturn(isup_local(g) && isup_set(g, wm->mod, mask, reads) ? 1 : 0);
}
