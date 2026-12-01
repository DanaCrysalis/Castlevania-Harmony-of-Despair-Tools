// bh_menuitems.h: retained item rows of the menus (spec §5.9 `item_text` and the footer, v0.9 "Menus fully retained";
// DSS gap 6: Nathan's card descriptions by pair and the "LV. n  MP n" footer), included by bh_api.h inside namespace bh
// after bh_menutext.h. Lua:
//   hod.item_text(item, text_id) -> true / false: the item's description in every menu that shows one (the item
//     description 823C90C0's answer) is the game text `text_id` (a whole number 0-0xFFFFFFFE: the game's text id,
//     category << 22 | table << 16 | index, e.g. a row the mod's package added) until changed; nil: the game's own.
//   hod.menu_footer(item, lv, mp) -> true / false: the item's menu footer (823E4AB0) shows "LV. <lv>" on the left and
//     "MP <mp>" on the right (the game's layout 1, as the compiled DSS cards; whole numbers 0-99999; nil hides that
//     side); both nil: the game's own footer.
//   Both: item 0-8330; retained (callable at any time); this machine's menus only (nothing is sent); the latest mod
//   in load order that is on wins; false: the table is full (256 rows over the mods that are on).
// WASM: item_text(item, text_id) -> i32 (text_id -1: the game's own); menu_footer(item, lv, mp) -> i32 (-1 hides a
// side; both -1: the game's own).
#pragma once
// (included by bh_api.h inside namespace bh, after bh_menutext.h)

static const int kMenuItemMax = 256;
static const uint32_t kMenuItemLast = 0x208A, kFooterMax = 99999;
enum MenuItemKind : uint8_t { MI_TEXT = 1, MI_FOOTER };
struct MenuItemEntry {
  const Mod* mod;   // (null: free)
  uint8_t kind;
  uint16_t item;
  int32_t a, b;     // MI_TEXT: a = the text id; MI_FOOTER: a = lv, b = mp (-1 hidden)
};
static MenuItemEntry g_mitems[kMenuItemMax];
static SRWLOCK g_mitems_lk = SRWLOCK_INIT;
static std::atomic<int> g_mitems_n{0};   // (rows in use: the menu hooks' quick out)

static bool menu_item_set(const Mod* mod, uint8_t kind, uint16_t item, bool withdraw, int32_t a, int32_t b) {
  bool ok = true;
  AcquireSRWLockExclusive(&g_mitems_lk);
  MenuItemEntry* e = nullptr;
  for (MenuItemEntry& m : g_mitems)
    if (m.mod == mod && m.kind == kind && m.item == item) e = &m;
  if (withdraw) {
    if (e) e->mod = nullptr, g_mitems_n.fetch_sub(1);
  } else {
    bool fresh = !e;
    for (int i = 0; i < kMenuItemMax && !e; i++)
      if (!g_mitems[i].mod) e = &g_mitems[i];
    for (int i = 0; i < kMenuItemMax && !e; i++)   // (full: a row of a mod that is off is never shown again)
      if (g_mitems[i].mod->off.load()) e = &g_mitems[i], fresh = false;
    if (e) {
      if (fresh) g_mitems_n.fetch_add(1);
      *e = {mod, kind, item, a, b};
    } else {
      ok = false;
    }
  }
  ReleaseSRWLockExclusive(&g_mitems_lk);
  return ok;
}
// A mod record going for good (bh_loader.h loaded_free)
static void menu_items_drop(const Mod* mod) {
  AcquireSRWLockExclusive(&g_mitems_lk);
  for (MenuItemEntry& m : g_mitems)
    if (m.mod == mod) m.mod = nullptr, g_mitems_n.fetch_sub(1);
  ReleaseSRWLockExclusive(&g_mitems_lk);
}
// The row for (kind, item) of the latest mod in load order that is on; false: none
static bool menu_item_get(uint8_t kind, uint32_t item, int32_t* a, int32_t* b) {
  if (item > kMenuItemLast || !g_mitems_n.load(std::memory_order_relaxed)) return false;
  const MenuItemEntry* best = nullptr;
  AcquireSRWLockShared(&g_mitems_lk);
  for (const MenuItemEntry& m : g_mitems)
    if (m.mod && m.kind == kind && m.item == item && !m.mod->off.load() && (!best || m.mod->index > best->mod->index))
      best = &m;
  if (best) *a = best->a, *b = best->b;
  ReleaseSRWLockShared(&g_mitems_lk);
  return best != nullptr;
}

static uint16_t menu_item_arg(lua_State* L, const char* fn) {
  int isint = 0;
  lua_Integer item = lua_tointegerx(L, 1, &isint);
  if (!isint || item < 0 || item > (lua_Integer)kMenuItemLast)
    luaL_error(L, "%s: item must be a whole number 0-8330", fn);
  return (uint16_t)item;
}
static int api_item_text(lua_State* L) {
  uint16_t item = menu_item_arg(L, "hod.item_text");
  bool withdraw = lua_isnoneornil(L, 2);
  int isint = 0;
  lua_Integer id = withdraw ? 0 : lua_tointegerx(L, 2, &isint);
  if (!withdraw && (!isint || id < 0 || id > 0xFFFFFFFELL))
    return luaL_error(L, "hod.item_text: text_id must be a whole number 0-0xFFFFFFFE or nil");
  lm_charge(L, kGetCost);
  lua_pushboolean(L, menu_item_set(lm_of(L)->mod, MI_TEXT, item, withdraw, (int32_t)(uint32_t)id, 0));
  return 1;
}
static int api_menu_footer(lua_State* L) {
  uint16_t item = menu_item_arg(L, "hod.menu_footer");
  int32_t v[2] = {-1, -1};
  for (int k = 0; k < 2; k++) {
    if (lua_isnoneornil(L, 2 + k)) continue;
    int isint = 0;
    lua_Integer n = lua_tointegerx(L, 2 + k, &isint);
    if (!isint || n < 0 || n > (lua_Integer)kFooterMax)
      return luaL_error(L, "hod.menu_footer: lv and mp must be whole numbers 0-99999 or nil");
    v[k] = (int32_t)n;
  }
  lm_charge(L, kGetCost);
  bool withdraw = v[0] < 0 && v[1] < 0;
  lua_pushboolean(L, menu_item_set(lm_of(L)->mod, MI_FOOTER, item, withdraw, v[0], v[1]));
  return 1;
}
m3ApiRawFunction(wapi_item_text) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, item);
  m3ApiGetArg(int32_t, id);
  if (item < 0 || (uint32_t)item > kMenuItemLast) m3ApiTrap("hod.item_text: item must be 0-8330");
  if (!wm_pay(runtime, kGetCost)) m3ApiTrap(wm_pay_trap(runtime));
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  m3ApiReturn(menu_item_set(wm->mod, MI_TEXT, (uint16_t)item, id == -1, id, 0) ? 1 : 0);
}
m3ApiRawFunction(wapi_menu_footer) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, item);
  m3ApiGetArg(int32_t, lv);
  m3ApiGetArg(int32_t, mp);
  if (item < 0 || (uint32_t)item > kMenuItemLast) m3ApiTrap("hod.menu_footer: item must be 0-8330");
  if (lv < -1 || lv > (int32_t)kFooterMax || mp < -1 || mp > (int32_t)kFooterMax)
    m3ApiTrap("hod.menu_footer: lv and mp must be 0-99999 (-1 hidden)");
  if (!wm_pay(runtime, kGetCost)) m3ApiTrap(wm_pay_trap(runtime));
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  m3ApiReturn(menu_item_set(wm->mod, MI_FOOTER, (uint16_t)item, lv < 0 && mp < 0, lv, mp) ? 1 : 0);
}
