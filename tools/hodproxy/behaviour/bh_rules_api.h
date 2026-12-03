// bh_rules_api.h: the script calls of the lock-free tables (bh_rules.h; item 7), included by bh_api.h.
// Lua:
//   hod.claim_skill{kind, index [, result = "handled"|"refuse"|"native", mp_cost = n, player = h, order = n]} -> handle
//     (the same handle again for the same (kind, index, player)); another mod's added row is an error
//   hod.damage_rule{target = player, [when = {elements =, status =},] cancel = true | scale = n | set = n
//     [, strip_status =, seconds =, order =]} -> handle
//   hod.attack_rule{player = p, add_elements = ... [, hits = n, seconds = n, order =]} -> handle
//   hod.modifier{stat = "mp_gain" | "str" | "int" | "def" | "lck" | "atk" | "speed" | "jump" | "attack_speed" |
//     "mp_regen" | "air_jumps" | "backdash" | "kick" | "can_kick" | "air_backdash" | "ability.<name or 1-43>" [, player = p, add = n, scale = n, source = "hit"|"curse"|"item"|"hearts"|"other" (mp_gain only;
//     "curse" is the curse status's drain, a negative amount), weapon = n (atk only: the global weapon index the getter
//     reads, 0-65535; Lua only), at_least = n, at_most = n, seconds =, order =]} -> handle;
//     hod.set_modifier(h, {add =, scale =, at_least = n or false, at_most = n or false}) -> bool
//     (at_least / at_most: the value after this modifier's scale and add is held at or above / at or below n, in
//     chain order, so later modifiers still change it; false clears one. Pluto + Griffin: speed at_least 200)
//     (mp_regen: the natural MP regeneration per second, stats +0x2C, Simon's 1.0; the result is held at 0-10000)
//     (air_jumps: the air jumps before landing; the chain starts from the native 1, the result is rounded and held at
//     0-3; base-game characters only, every machine's copy (a host character has move.air_jumps_max))
//     (backdash: the ground backdash's speed and distance in percent of stock, the game's own body+400 field;
//     kick: the dive kick's speed in percent (both axes, so its angle stays), held at 10-400 %;
//     can_kick: from the character's own answer, 1 or 0 (Charlotte, Yoko), a result of 0.5 or more lets the player
//     dive kick; air_backdash: backdashes in the air before landing, from 0, rounded and held at 0-3, the ground
//     backdash's push (base-game characters only, the local player))
//     (ability.<name or id> (Equipment abilities 2026-12-04): an armour ability granted, stacking with what is worn: the
//     chain from 0 is added to the equipment sum by the game's own rule for that id (bh_ability.h); counts (the rings)
//     take floor(n), up to 6; local players)
//   hod.withdraw(h) -> bool (a claim on an added row returns to its default and stays; the rest go);
//   hod.rule_uses(h) -> hits / swings counted (damage and attack rules), else nil
//   hod.body_override(p [, {frame_map = {[from] = to, ...}, palette = n, palette_of = "name", hide = bool,
//                           tint = 0xRRGGBB or {c1, ..., cN, period = seconds}}]) -> bool
//     (no options: cleared). palette_of (DSS step 6, nathan.h E3's effect_palette): a draw of a frame frame_map names
//     uses that loaded resource's palette table (a copy of the body's resource) at row palette, row 0 when palette is
//     left out; until that resource is loaded such a draw shows the game's own frame and palette
//     (the compiled Nathan's fallback). Other frames are not affected.
//     tint (equipment effects 2026-12-03): the body drawn multiplied by that colour, every frame (features.h
//     behaviour_frame_draw: 823D2648's r8); 2-8 colours blend from each to the next over period (0.1-60 s, default 1)
// A full table returns nil (a soft limit, v0.3 B); a bad argument raises. Options a later engine build will take
// (character, absorb, flag, after_hit_seconds, weapon, scale on attacks, swing_motions, part, round, other stats) raise
// "not in this engine build" rather than being ignored.
// WASM imports (handles as WASM handles, 0 = none; a bad argument traps):
//   claim_skill(i32 kind, i32 index, i32 result, f64 mp_cost, i32 player, i32 order) -> i32
//   damage_rule(i32 target, i32 elements, i32 status, i32 op (0 none, 1 cancel, 2 scale, 3 set), f64 value,
//               i32 strip, f64 seconds, i32 order) -> i32
//   attack_rule(i32 player, i32 add, i32 hits, f64 seconds, i32 order) -> i32
//   modifier(i32 player, i32 stat (1 mp_gain, 2 str, 3 int, 4 def, 5 lck, 6 atk, 7 speed, 8 jump, 9 attack_speed,
//            10 mp_regen, 11 air_jumps, 12 backdash, 13 kick, 14 can_kick, 15 air_backdash, 16 ability), i32 source (-1 any; mp_gain only: 0-4;
//            ability: the ability id 1-43), f64 add, f64 scale, f64 seconds, i32 order) -> i32
//   set_modifier(i32 h, f64 add, f64 scale) -> i32;  withdraw(i32 h) -> i32;  rule_uses(i32 h) -> i32 (-1: none)
//   modifier_limits(i32 h, f64 at_least, f64 at_most) -> i32: both limits at once (NaN: none on that side)
//   body_override(i32 player, i32 palette (-1 the game's), i32 hide, i32* pairs (from, to), i32 npairs) -> i32
//   body_override_palette(body_override's arguments, palette_of ptr, i32 len (0: none)) -> i32
//   body_override_tint(body_override_palette's arguments, i32* colours (0xRRGGBB), i32 ncolours (0-8, 0: none),
//                      f64 period (seconds, 0.1-60)) -> i32
// Every call is immediate (v0.6 C: tables are set and cleared from any handler) and kept by a stopped call (v0.16).
#pragma once
// (included by bh_api.h inside namespace bh)

static const int kRuleCallCost = 16;   // instructions per call (plus per frame-map pair)

// --- the operations (plain C; the mod's own entry, under its lock) ------------------------------------------------------

static uint64_t rule_make_handle(Mod& m, Kind k, RuleTable t, uint32_t id, uint64_t player) {
  int32_t owner = -1;
  HandleSlot hs;
  if (player && handle_get(g_handles, player, K_PLAYER, &hs)) owner = hs.owner;
  return handle_make(g_handles, k, m.index, owner, ((uint64_t)t << 32) | id, now_ms());
}
// (table, id) of one of this mod's rule handles
static bool rule_of(Mod& m, uint64_t h, RuleTable* t, uint32_t* id) {
  HandleSlot hs;
  if (!h || !handle_get(g_handles, h, K_NONE, &hs) || hs.mod != m.index) return false;
  if (hs.kind != K_CLAIM && hs.kind != K_RULE && hs.kind != K_MODIFIER) return false;
  *t = (RuleTable)(hs.ref >> 32);
  *id = (uint32_t)hs.ref;
  return *t < RT_BODY;
}
static uint64_t rule_expiry(double s) { return s > 0 ? now_ms() + (uint64_t)(s * 1000.0 + 0.5) : 0; }

static uint64_t rules_claim(Mod& m, int32_t kind, int32_t index, uint64_t player, uint8_t result, float mp,
                            int32_t order, bool* full) {
  ModRules& r = m.rules;
  *full = false;
  int i = 0;
  while (i < r.claims.n && !(r.claims.r[i].kind == kind && r.claims.r[i].index == index && r.claims.r[i].player == player))
    i++;
  if (i == r.claims.n) {
    if (r.claims.n >= kMaxClaims) {
      *full = true;
      return 0;
    }
    Claim c = {};
    c.id = r.next_id++;
    c.kind = kind, c.index = index, c.player = player;
    c.at_load = m.loading;
    if (!(c.h = rule_make_handle(m, K_CLAIM, RT_CLAIM, c.id, player))) return 0;   // (no handle: nothing changes)
    r.claims.r[r.claims.n++] = c;
  }
  Claim& c = r.claims.r[i];
  if (!c.h && !(c.h = rule_make_handle(m, K_CLAIM, RT_CLAIM, c.id, player))) return 0;
  c.result = result, c.mp_cost = mp, c.order = order;
  if (m.loading) c.load_result = result, c.load_mp = mp, c.load_order = order;
  else if (c.at_load) c.changed = true;
  rules_publish(r, RT_CLAIM);
  return c.h;
}

// A full table first drops its expired rules (time out, or an attack rule's swings used up)
template <class S>
static int rules_purge_expired(S& s, RuleCounter* ctr) {
  uint64_t now = now_ms();
  int k = 0;
  for (int i = 0; i < s.n; i++) {
    bool dead = s.r[i].expires_ms && now >= s.r[i].expires_ms;
    if (dead) rules_release(s.r[i].h);
    else s.r[k++] = s.r[i];
  }
  (void)ctr;
  int gone = s.n - k;
  s.n = k;
  return gone;
}
static void rules_make_room(ModRules& r, RuleTable t) {
  if (t == RT_DAMAGE && r.damage.n >= kMaxDamageRules && rules_purge_expired(r.damage, r.ctr_damage)) {
    r.slots_damage = rules_slots_of(r.damage);
    rules_publish(r, RT_DAMAGE);
  }
  if (t == RT_ATTACK && r.attack.n >= kMaxAttackRules) {
    int k = 0;
    uint64_t now = now_ms();
    for (int i = 0; i < r.attack.n; i++) {
      const AttackRule& a = r.attack.r[i];
      bool dead = (a.expires_ms && now >= a.expires_ms) || (a.hits && r.ctr_attack[a.slot].uses.load() >= (uint32_t)a.hits &&
                                                            r.ctr_attack[a.slot].covered.load() == 0);
      if (dead) rules_release(a.h);
      else r.attack.r[k++] = a;
    }
    if (k != r.attack.n) {
      r.attack.n = k;
      r.slots_attack = rules_slots_of(r.attack);
      rules_publish(r, RT_ATTACK);
    }
  }
  if (t == RT_MODIFIER && r.mods.n >= kMaxModifiers && rules_purge_expired(r.mods, nullptr)) rules_publish(r, RT_MODIFIER);
}

static uint64_t rules_damage(Mod& m, const DamageRule& in) {
  ModRules& r = m.rules;
  rules_make_room(r, RT_DAMAGE);
  int slot = rules_slot(r.slots_damage, kMaxDamageRules);
  if (r.damage.n >= kMaxDamageRules || slot < 0) return 0;
  DamageRule d = in;
  d.id = r.next_id++;
  d.slot = (uint8_t)slot;
  d.stage = !m.loading;
  d.h = rule_make_handle(m, K_RULE, RT_DAMAGE, d.id, d.target);
  if (!d.h) return 0;
  r.ctr_damage[slot].uses.store(0);
  r.slots_damage |= 1ull << slot;
  r.damage.r[r.damage.n++] = d;
  rules_publish(r, RT_DAMAGE);
  return d.h;
}

static uint64_t rules_attack(Mod& m, const AttackRule& in) {
  ModRules& r = m.rules;
  rules_make_room(r, RT_ATTACK);
  int slot = rules_slot(r.slots_attack, kMaxAttackRules);
  if (r.attack.n >= kMaxAttackRules || slot < 0) return 0;
  AttackRule a = in;
  a.id = r.next_id++;
  a.slot = (uint8_t)slot;
  a.stage = !m.loading;
  a.h = rule_make_handle(m, K_RULE, RT_ATTACK, a.id, a.player);
  if (!a.h) return 0;
  r.ctr_attack[slot].uses.store(0);
  r.ctr_attack[slot].last_weapon.store(0);
  r.ctr_attack[slot].covered.store(0);
  r.slots_attack |= 1ull << slot;
  r.attack.r[r.attack.n++] = a;
  rules_publish(r, RT_ATTACK);
  return a.h;
}

static uint64_t rules_modifier(Mod& m, const Modifier& in) {
  ModRules& r = m.rules;
  rules_make_room(r, RT_MODIFIER);
  if (r.mods.n >= kMaxModifiers) return 0;
  Modifier x = in;
  x.id = r.next_id++;
  x.stage = !m.loading;
  x.h = rule_make_handle(m, K_MODIFIER, RT_MODIFIER, x.id, x.player);
  if (!x.h) return 0;
  r.mods.r[r.mods.n++] = x;
  rules_publish(r, RT_MODIFIER);
  return x.h;
}

static bool rules_set_modifier(Mod& m, uint64_t h, bool has_add, double add, bool has_scale, double scale) {
  RuleTable t;
  uint32_t id;
  if (!rule_of(m, h, &t, &id) || t != RT_MODIFIER) return false;
  int i = rules_find(m.rules.mods, id);
  if (i < 0) return false;
  if (has_add) m.rules.mods.r[i].add = add;
  if (has_scale) m.rules.mods.r[i].scale = scale;
  rules_publish(m.rules, RT_MODIFIER);
  return true;
}
// at_least / at_most of a modifier: set (bit set in `set`, value in lo / hi) or cleared (bit in `clear`)
static bool rules_limit_modifier(Mod& m, uint64_t h, uint8_t set, uint8_t clear, double lo, double hi) {
  RuleTable t;
  uint32_t id;
  if (!rule_of(m, h, &t, &id) || t != RT_MODIFIER) return false;
  int i = rules_find(m.rules.mods, id);
  if (i < 0) return false;
  Modifier& x = m.rules.mods.r[i];
  x.lim = (uint8_t)((x.lim & ~clear) | set);
  if (set & 1) x.lo = lo;
  if (set & 2) x.hi = hi;
  rules_publish(m.rules, RT_MODIFIER);
  return true;
}

template <class S>
static bool rules_remove_id(S& s, uint32_t id) {
  int i = rules_find(s, id);
  if (i < 0) return false;
  rules_release(s.r[i].h);
  memmove(&s.r[i], &s.r[i + 1], sizeof(s.r[0]) * (size_t)(s.n - i - 1));
  s.n--;
  return true;
}

static bool rules_withdraw(Mod& m, uint64_t h) {
  RuleTable t;
  uint32_t id;
  if (!rule_of(m, h, &t, &id)) return false;
  ModRules& r = m.rules;
  if (t == RT_CLAIM) {
    int i = rules_find(r.claims, id);
    if (i < 0) return false;
    Claim& c = r.claims.r[i];
    if (c.added_row) {   // (an added row is never removed: back to its default, v0.10)
      c.result = c.row_default, c.mp_cost = 0;
      if (m.loading) c.load_result = c.row_default, c.load_mp = 0;
      else c.changed = true;
    } else if (!rules_remove_id(r.claims, id)) {
      return false;
    }
    rules_publish(r, RT_CLAIM);
    return true;
  }
  bool ok = false;
  if (t == RT_DAMAGE && (ok = rules_remove_id(r.damage, id))) r.slots_damage = rules_slots_of(r.damage);
  if (t == RT_ATTACK && (ok = rules_remove_id(r.attack, id))) r.slots_attack = rules_slots_of(r.attack);
  if (t == RT_MODIFIER) ok = rules_remove_id(r.mods, id);
  if (ok) rules_publish(r, t);
  return ok;
}

// Hits / swings counted by a damage or attack rule, or -1
static int64_t rules_uses(Mod& m, uint64_t h) {
  RuleTable t;
  uint32_t id;
  if (!rule_of(m, h, &t, &id)) return -1;
  if (t == RT_DAMAGE) {
    int i = rules_find(m.rules.damage, id);
    return i < 0 ? -1 : (int64_t)m.rules.ctr_damage[m.rules.damage.r[i].slot].uses.load();
  }
  if (t == RT_ATTACK) {
    int i = rules_find(m.rules.attack, id);
    return i < 0 ? -1 : (int64_t)m.rules.ctr_attack[m.rules.attack.r[i].slot].uses.load();
  }
  return -1;
}

// Sets (or, with nothing to override, clears) the body override of player p; false when the table is full
// (palette_of: FNV-1 of a resource name, 0 none; it only matters with frame_map entries)
// (tint: ntint colours 0xRRGGBB, blended over tint_ms; ntint 0: none)
static bool rules_body(Mod& m, uint64_t p, int32_t palette, bool hide, const int32_t* from, const int32_t* to, int n,
                       uint32_t palette_of = 0, const uint32_t* tint = nullptr, int ntint = 0, uint32_t tint_ms = 0) {
  ModRules& r = m.rules;
  int i = 0;
  while (i < r.body.n && r.body.r[i].player != p) i++;
  if (!n && palette < 0 && !hide && !ntint) {
    if (i < r.body.n) {
      r.body.r[i] = r.body.r[--r.body.n];
      rules_publish(r, RT_BODY);
    }
    return true;
  }
  if (i == r.body.n) {
    if (r.body.n >= kMaxBodyOverrides) return false;
    r.body.n++;
  }
  BodyOverride& b = r.body.r[i];
  b.player = p;
  b.palette = palette;
  b.palette_of = n ? palette_of : 0;
  b.hide = hide;
  b.nmap = (uint8_t)n;
  for (int k = 0; k < n; k++) b.from[k] = from[k], b.to[k] = to[k];
  b.ntint = (uint8_t)ntint;
  for (int k = 0; k < kMaxBodyTint; k++) b.tint[k] = k < ntint ? tint[k] & 0xFFFFFF : 0;
  b.tint_ms = ntint > 1 ? tint_ms : 0;
  rules_publish(r, RT_BODY);
  return true;
}

// --- Lua (phase 1: arguments, may raise; phase 2: the operation, plain C; phase 3: the result) ---------------------------

// Only known option names; the ones a later build takes raise "not in this engine build"
static void rl_keys(lua_State* L, int t, const char* fn, const char* const* ok, const char* const* later) {
  lua_pushnil(L);
  while (lua_next(L, t)) {
    if (lua_type(L, -2) != LUA_TSTRING) luaL_error(L, "%s: option names are strings", fn);
    const char* k = lua_tostring(L, -2);
    bool known = false;
    for (int i = 0; ok[i] && !known; i++) known = !strcmp(k, ok[i]);
    for (int i = 0; later && later[i] && !known; i++)
      if (!strcmp(k, later[i])) luaL_error(L, "%s: '%s' is not in this engine build", fn, k);
    if (!known) luaL_error(L, "%s: unknown option '%s'", fn, k);
    lua_pop(L, 1);
  }
}
static bool rl_int(lua_State* L, int t, const char* k, lua_Integer lo, lua_Integer hi, const char* fn,
                   lua_Integer* out) {
  if (lua_getfield(L, t, k) == LUA_TNIL) {
    lua_pop(L, 1);
    return false;
  }
  int isint = 0;
  lua_Integer v = lua_tointegerx(L, -1, &isint);
  if (!isint || v < lo || v > hi) luaL_error(L, "%s: %s must be an integer from %I to %I", fn, k, lo, hi);
  lua_pop(L, 1);
  *out = v;
  return true;
}
static bool rl_num(lua_State* L, int t, const char* k, double lo, double hi, const char* fn, double* out) {
  if (lua_getfield(L, t, k) == LUA_TNIL) {
    lua_pop(L, 1);
    return false;
  }
  int isnum = 0;
  double v = (double)lua_tonumberx(L, -1, &isnum);
  if (!isnum || !(v >= lo && v <= hi)) luaL_error(L, "%s: %s must be a number from %f to %f", fn, k, lo, hi);
  lua_pop(L, 1);
  *out = v;
  return true;
}
// A player handle option (0 when absent and not required)
static uint64_t rl_player(lua_State* L, int t, const char* k, const char* fn, bool required) {
  int ty = lua_getfield(L, t, k);
  uint64_t h = ty == LUA_TNIL ? 0 : lm_to_handle(L, -1, K_PLAYER);
  lua_pop(L, 1);
  if (ty != LUA_TNIL && !h) luaL_error(L, "%s: %s must be a player", fn, k);
  if (required && !h) luaL_error(L, "%s: %s (a player) is required", fn, k);
  return h;
}
static uint64_t rl_seconds(lua_State* L, int t, const char* fn) {
  double s = 0;
  if (rl_num(L, t, "seconds", 1.0 / 60, 31536000.0, fn, &s)) return rule_expiry(s);
  return 0;
}
static int32_t rl_order(lua_State* L, int t, const char* fn) {
  lua_Integer o = 0;
  rl_int(L, t, "order", -1000000, 1000000, fn, &o);
  return (int32_t)o;
}
static int rl_push_handle(lua_State* L, uint64_t h) {
  if (h) lm_push_handle(L, h);
  else lua_pushnil(L);
  return 1;
}

static int api_claim_skill(lua_State* L) {
  static const char* const kOk[] = {"kind", "index", "result", "mp_cost", "player", "order", nullptr};
  static const char* const kLater[] = {"character", nullptr};
  const char* fn = "hod.claim_skill";
  luaL_checktype(L, 1, LUA_TTABLE);
  rl_keys(L, 1, fn, kOk, kLater);
  lua_Integer kind = 0, index = 0;
  lua_getfield(L, 1, "kind");   // (1-11 or a name of hod.cast_kinds, as hod.on's filter and the skill calls take)
  kind = lua_isnil(L, -1) ? 0 : cast_kind_of(L, -1);
  lua_pop(L, 1);
  if (!kind) luaL_error(L, "%s: kind (1-11 or a name of hod.cast_kinds) is required", fn);
  if (!rl_int(L, 1, "index", 0, 65535, fn, &index)) luaL_error(L, "%s: index (0-65535) is required", fn);
  int result = CR_HANDLED;
  if (lua_getfield(L, 1, "result") != LUA_TNIL && (result = cast_answer_of(L, -1)) < 0)
    luaL_error(L, "%s: result must be \"handled\", \"refuse\" or \"native\"", fn);
  lua_pop(L, 1);
  double mp = 0;
  rl_num(L, 1, "mp_cost", 0, 9999, fn, &mp);
  uint64_t player = rl_player(L, 1, "player", fn, false);
  int32_t order = rl_order(L, 1, fn);
  Mod& m = *lm_of(L)->mod;
  int owner = rules_row_owner((int32_t)kind, (int32_t)index);
  if (owner >= 0 && owner != m.index) luaL_error(L, "%s: %d/%d is another mod's added row", fn, (int)kind, (int)index);
  lm_charge(L, kRuleCallCost);
  bool full = false;   // phase 2
  uint64_t h = rules_claim(m, (int32_t)kind, (int32_t)index, player, (uint8_t)result, (float)mp, order, &full);
  return rl_push_handle(L, h);   // phase 3
}

static int api_damage_rule(lua_State* L) {
  static const char* const kOk[] = {"target", "when", "cancel", "scale", "set", "strip_status", "seconds", "order",
                                    "heals", nullptr};
  static const char* const kLater[] = {"absorb", "flag", "after_hit_seconds", nullptr};
  static const char* const kWhen[] = {"elements", "status", nullptr};
  const char* fn = "hod.damage_rule";
  luaL_checktype(L, 1, LUA_TTABLE);
  rl_keys(L, 1, fn, kOk, kLater);
  DamageRule d = {};
  d.target = rl_player(L, 1, "target", fn, true);
  if (lua_getfield(L, 1, "when") != LUA_TNIL) {
    if (lua_type(L, -1) != LUA_TTABLE) luaL_error(L, "%s: when must be a table", fn);
    int w = lua_gettop(L);
    rl_keys(L, w, "hod.damage_rule when", kWhen, nullptr);
    lua_getfield(L, w, "elements");
    d.elements = bits_of(L, -1) & kElementMask;
    lua_getfield(L, w, "status");
    d.status = bits_of(L, -1) & kStatusMask;
    lua_pop(L, 2);
  }
  lua_pop(L, 1);
  int ops = 0;
  if (lua_getfield(L, 1, "cancel") != LUA_TNIL) {
    if (!lua_toboolean(L, -1)) luaL_error(L, "%s: cancel is true or left out", fn);
    d.op = DO_CANCEL, ops++;
  }
  lua_pop(L, 1);
  if (rl_num(L, 1, "scale", 0, 1e6, fn, &d.value)) d.op = DO_SCALE, ops++;
  double set = 0;
  if (rl_num(L, 1, "set", 0, 1e9, fn, &set)) d.op = DO_SET, d.value = set, ops++;
  if (ops > 1) luaL_error(L, "%s: one of cancel, scale and set", fn);
  if (lua_getfield(L, 1, "strip_status") != LUA_TNIL) d.strip = bits_of(L, -1) & kStatusMask;
  lua_pop(L, 1);
  if (!ops && !d.strip) luaL_error(L, "%s: cancel, scale, set or strip_status is required", fn);
  lua_getfield(L, 1, "heals");
  if (lua_toboolean(L, -1))
    luaL_error(L, "%s: heals = true is not in this engine build (heals don't reach the damage hook)", fn);
  lua_pop(L, 1);
  d.expires_ms = rl_seconds(L, 1, fn);
  d.order = rl_order(L, 1, fn);
  lm_charge(L, kRuleCallCost);
  return rl_push_handle(L, rules_damage(*lm_of(L)->mod, d));
}

static int api_attack_rule(lua_State* L) {
  static const char* const kOk[] = {"player", "add_elements", "hits", "seconds", "order", nullptr};
  static const char* const kLater[] = {"weapon", "scale", "swing_motions", nullptr};
  const char* fn = "hod.attack_rule";
  luaL_checktype(L, 1, LUA_TTABLE);
  rl_keys(L, 1, fn, kOk, kLater);
  AttackRule a = {};
  a.player = rl_player(L, 1, "player", fn, true);
  lua_getfield(L, 1, "add_elements");
  a.add = bits_of(L, -1);
  lua_pop(L, 1);
  if (!a.add) luaL_error(L, "%s: add_elements (names or bits) is required", fn);
  lua_Integer hits = 0;
  rl_int(L, 1, "hits", 1, 1000000, fn, &hits);
  a.hits = (int32_t)hits;
  a.expires_ms = rl_seconds(L, 1, fn);
  a.order = rl_order(L, 1, fn);
  lm_charge(L, kRuleCallCost);
  return rl_push_handle(L, rules_attack(*lm_of(L)->mod, a));
}

static const char* const kMpSourceNames[] = {"other", "hit", "curse", "item", "hearts", nullptr};

// at_least / at_most from options table idx: bits set (number) and cleared (false; allow_false only)
static void rl_limits(lua_State* L, int idx, const char* fn, bool allow_false, uint8_t* set, uint8_t* clear, double* lo,
                      double* hi) {
  static const char* const kKeys[] = {"at_least", "at_most"};
  for (int k = 0; k < 2; k++) {
    if (lua_getfield(L, idx, kKeys[k]) == LUA_TBOOLEAN && allow_false && !lua_toboolean(L, -1)) {
      *clear |= (uint8_t)(1 << k);
    } else if (!lua_isnil(L, -1)) {
      int isnum = 0;
      lua_Number v = lua_tonumberx(L, -1, &isnum);
      if (!isnum || !(v >= -1e9 && v <= 1e9))
        luaL_error(L, "%s: %s must be a number within 1e9%s", fn, kKeys[k], allow_false ? " (or false)" : "");
      *set |= (uint8_t)(1 << k);
      (k ? *hi : *lo) = v;
    }
    lua_pop(L, 1);
  }
  if ((*set & 3) == 3 && *lo > *hi) luaL_error(L, "%s: at_least is above at_most", fn);
}

static int api_modifier(lua_State* L) {
  static const char* const kOk[] = {"player", "stat", "add", "scale", "source", "seconds", "order", "weapon",
                                    "at_least", "at_most", nullptr};
  static const char* const kLater[] = {"part", "round", nullptr};
  static const char* const kStatsLater[] = {"con", "mnd", "subweapon_cost", "mastery", "gravity", nullptr};
  static const struct {
    const char* name;
    uint8_t stat;
  } kStats[] = {{"mp_gain", MS_MP_GAIN}, {"str", MS_STR}, {"int", MS_INT}, {"def", MS_DEF}, {"lck", MS_LCK},
                {"atk", MS_ATK}, {"speed", MS_SPEED}, {"jump", MS_JUMP},
                {"attack_speed", MS_ATTACK_SPEED}, {"mp_regen", MS_MP_REGEN}, {"air_jumps", MS_AIR_JUMPS},
                {"backdash", MS_BACKDASH}, {"kick", MS_KICK}, {"can_kick", MS_CAN_KICK},
                {"air_backdash", MS_AIR_BACKDASH}};
  const char* fn = "hod.modifier";
  luaL_checktype(L, 1, LUA_TTABLE);
  rl_keys(L, 1, fn, kOk, kLater);
  Modifier x = {};
  x.scale = 1;
  x.source = kAnySource;
  lua_getfield(L, 1, "stat");
  const char* st = lua_type(L, -1) == LUA_TSTRING ? lua_tostring(L, -1) : nullptr;
  if (!st) luaL_error(L, "%s: stat (a name) is required", fn);
  for (const auto& k : kStats)
    if (!strcmp(st, k.name)) x.stat = k.stat;
  int ability = ability_parse(st);   // ("ability.<name>" / "ability.<1-43>": spec "Equipment abilities")
  if (ability < 0)
    luaL_error(L, "%s: '%s' is not an ability (ability.<1-43>, or a name such as ability.thief_ring: the spec's "
               "\"Equipment abilities\" table)", fn, st);
  if (ability > 0) x.stat = MS_ABILITY;
  if (!x.stat) {
    for (int i = 0; kStatsLater[i]; i++)
      if (!strcmp(st, kStatsLater[i]))
        luaL_error(L, "%s: stat '%s' is not in this engine build (mp_gain, str, int, def, lck, atk, speed, "
                   "jump, attack_speed, mp_regen, air_jumps, backdash, kick, can_kick, air_backdash)", fn, st);
    luaL_error(L, "%s: unknown stat '%s'", fn, st);
  }
  lua_pop(L, 1);
  x.player = rl_player(L, 1, "player", fn, false);
  rl_num(L, 1, "add", -1e9, 1e9, fn, &x.add);
  rl_num(L, 1, "scale", 0, 1e6, fn, &x.scale);
  if (lua_getfield(L, 1, "source") != LUA_TNIL) {
    if (x.stat != MS_MP_GAIN) luaL_error(L, "%s: source is for mp_gain only", fn);
    int s = -1;
    if (lua_type(L, -1) == LUA_TSTRING)
      for (int i = 0; kMpSourceNames[i]; i++)
        if (!strcmp(lua_tostring(L, -1), kMpSourceNames[i])) s = i;
    if (s < 0 && lua_type(L, -1) == LUA_TSTRING && !strcmp(lua_tostring(L, -1), "regen"))
      luaL_error(L, "%s: source \"regen\" is gone: natural regeneration never passes the MP gain call (stat "
                 "\"mp_regen\" changes it); the old code 2 is \"curse\", the curse status's drain", fn);
    if (s < 0) luaL_error(L, "%s: source must be \"hit\", \"curse\", \"item\", \"hearts\" or \"other\"", fn);
    x.source = (uint8_t)s;
  }
  lua_pop(L, 1);
  if (ability > 0) x.source = (uint8_t)ability;
  lua_Integer weapon = 0;
  if (rl_int(L, 1, "weapon", 0, 65535, fn, &weapon)) {   // (the global weapon index: the getter's r4)
    if (x.stat != MS_ATK) luaL_error(L, "%s: weapon is for atk only", fn);
    x.weapon1 = (int32_t)weapon + 1;
  }
  uint8_t none = 0;
  rl_limits(L, 1, fn, false, &x.lim, &none, &x.lo, &x.hi);
  x.expires_ms = rl_seconds(L, 1, fn);
  x.order = rl_order(L, 1, fn);
  lm_charge(L, kRuleCallCost);
  return rl_push_handle(L, rules_modifier(*lm_of(L)->mod, x));
}

static int api_set_modifier(lua_State* L) {
  static const char* const kOk[] = {"add", "scale", "at_least", "at_most", nullptr};
  const char* fn = "hod.set_modifier";
  uint64_t h = lm_to_handle(L, 1, K_MODIFIER);
  luaL_checktype(L, 2, LUA_TTABLE);
  rl_keys(L, 2, fn, kOk, nullptr);
  double add = 0, scale = 1, lo = 0, hi = 0;
  bool ha = rl_num(L, 2, "add", -1e9, 1e9, fn, &add), hs = rl_num(L, 2, "scale", 0, 1e6, fn, &scale);
  uint8_t set = 0, clear = 0;
  rl_limits(L, 2, fn, true, &set, &clear, &lo, &hi);
  lm_charge(L, kRuleCallCost);
  bool ok = h && rules_set_modifier(*lm_of(L)->mod, h, ha, add, hs, scale);
  if (ok && (set | clear)) ok = rules_limit_modifier(*lm_of(L)->mod, h, set, clear, lo, hi);
  lua_pushboolean(L, ok);
  return 1;
}

static int api_withdraw(lua_State* L) {
  uint64_t h = lm_to_handle(L, 1, K_NONE);
  lm_charge(L, kRuleCallCost);
  lua_pushboolean(L, h && rules_withdraw(*lm_of(L)->mod, h));
  return 1;
}

static int api_rule_uses(lua_State* L) {
  uint64_t h = lm_to_handle(L, 1, K_RULE);
  int64_t n = h ? rules_uses(*lm_of(L)->mod, h) : -1;
  if (n < 0) lua_pushnil(L);
  else lua_pushinteger(L, (lua_Integer)n);
  return 1;
}

// (bh_draw_api.h, included after this file: a resource name's check and its FNV-1)
static bool sprite_name_ok(const char* s, size_t n);
static uint32_t draw_name_hash(const char* s, size_t n);

static int api_body_override(lua_State* L) {
  static const char* const kOk[] = {"frame_map", "palette", "palette_of", "hide", "tint", nullptr};
  const char* fn = "hod.body_override";
  uint64_t p = lm_to_handle(L, 1, K_PLAYER);
  if (!p) luaL_error(L, "%s: the first argument must be a player", fn);
  int32_t from[kMaxBodyMap], to[kMaxBodyMap], n = 0, palette = -1;
  uint32_t palette_of = 0, tint[kMaxBodyTint] = {}, tint_ms = 0;
  int ntint = 0;
  bool hide = false;
  if (!lua_isnoneornil(L, 2)) {
    luaL_checktype(L, 2, LUA_TTABLE);
    rl_keys(L, 2, fn, kOk, nullptr);
    if (lua_getfield(L, 2, "frame_map") != LUA_TNIL) {
      if (lua_type(L, -1) != LUA_TTABLE) luaL_error(L, "%s: frame_map must be a table {[from] = to}", fn);
      int t = lua_gettop(L);
      lua_pushnil(L);
      while (lua_next(L, t)) {
        int ik = 0, iv = 0;
        lua_Integer k = lua_tointegerx(L, -2, &ik), v = lua_tointegerx(L, -1, &iv);
        if (lua_type(L, -2) != LUA_TNUMBER || !ik || !iv || k < 0 || k > 65535 || v < 0 || v > 65535)
          luaL_error(L, "%s: frame_map entries are frame numbers 0-65535", fn);
        if (n >= kMaxBodyMap) luaL_error(L, "%s: at most %d frame_map entries", fn, kMaxBodyMap);
        from[n] = (int32_t)k, to[n] = (int32_t)v, n++;
        lua_pop(L, 1);
      }
    }
    lua_pop(L, 1);
    lua_Integer pal = 0;
    if (rl_int(L, 2, "palette", 0, 255, fn, &pal)) palette = (int32_t)pal;
    if (lua_getfield(L, 2, "palette_of") != LUA_TNIL) {
      size_t sl = 0;
      const char* s = lua_type(L, -1) == LUA_TSTRING ? lua_tolstring(L, -1, &sl) : nullptr;
      if (!s || !sprite_name_ok(s, sl)) luaL_error(L, "%s: palette_of is a resource name, 1-31 printable bytes, no spaces", fn);
      palette_of = draw_name_hash(s, sl);
    }
    lua_pop(L, 1);
    lua_getfield(L, 2, "hide");
    hide = lua_toboolean(L, -1);
    lua_pop(L, 1);
    // tint: one colour, or {c1, ..., cN, period = seconds}
    int ty = lua_getfield(L, 2, "tint");
    if (ty == LUA_TNUMBER) {
      int isint = 0;
      lua_Integer c = lua_tointegerx(L, -1, &isint);
      if (!isint || c < 0 || c > 0xFFFFFF) luaL_error(L, "%s: tint is a colour 0x000000-0xFFFFFF", fn);
      tint[0] = (uint32_t)c, ntint = 1;
    } else if (ty == LUA_TTABLE) {
      int t = lua_gettop(L), nkeys = 0;
      lua_pushnil(L);
      while (lua_next(L, t)) {   // (only 1..N and period)
        bool ok = lua_type(L, -2) == LUA_TSTRING && !strcmp(lua_tostring(L, -2), "period");
        int ik = 0;
        lua_Integer k = lua_type(L, -2) == LUA_TNUMBER ? lua_tointegerx(L, -2, &ik) : 0;
        if (!ok && !(ik && k >= 1 && k <= kMaxBodyTint))
          luaL_error(L, "%s: tint is {colour, ... (1-%d), period = seconds}", fn, kMaxBodyTint);
        nkeys += !ok;
        lua_pop(L, 1);
      }
      for (int k = 1; k <= kMaxBodyTint + 1; k++) {
        int vt = lua_rawgeti(L, t, k);
        lua_pop(L, 1);
        if (vt == LUA_TNIL) break;
        lua_rawgeti(L, t, k);
        int isint = 0;
        lua_Integer c = lua_tointegerx(L, -1, &isint);
        lua_pop(L, 1);
        if (k > kMaxBodyTint || !isint || c < 0 || c > 0xFFFFFF)
          luaL_error(L, "%s: tint is {colour, ... (1-%d colours 0x000000-0xFFFFFF), period = seconds}", fn, kMaxBodyTint);
        tint[ntint++] = (uint32_t)c;
      }
      if (!ntint || ntint != nkeys) luaL_error(L, "%s: tint is {colour, ... (1-%d colours), period = seconds}", fn, kMaxBodyTint);
      double period = 1;
      rl_num(L, t, "period", 0.1, 60, fn, &period);
      tint_ms = (uint32_t)(period * 1000 + 0.5);
    } else if (ty != LUA_TNIL) {
      luaL_error(L, "%s: tint is a colour 0xRRGGBB or {colour, ..., period = seconds}", fn);
    }
    lua_pop(L, 1);
  }
  lm_charge(L, (size_t)kRuleCallCost + (size_t)n + (size_t)ntint);
  lua_pushboolean(L, rules_body(*lm_of(L)->mod, p, palette, hide, from, to, n, palette_of, tint, ntint, tint_ms));
  return 1;
}

// --- WebAssembly -------------------------------------------------------------------------------------------------------

// A WASM player handle argument: 0 when wh is 0 (none); *bad when it names no live player
static uint64_t wr_player(int32_t wh, bool* bad) {
  if (!wh) return 0;
  uint64_t h = handle_of_wasm(wh);
  if (!h || handle_kind(h) != K_PLAYER) *bad = true;
  return h;
}
static bool wr_seconds_ok(double s) { return s == 0 || (s >= 1.0 / 60 && s <= 31536000.0); }
static bool wr_order_ok(int32_t o) { return o >= -1000000 && o <= 1000000; }

m3ApiRawFunction(wapi_claim_skill) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, kind);
  m3ApiGetArg(int32_t, index);
  m3ApiGetArg(int32_t, result);
  m3ApiGetArg(double, mp);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, order);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  if (kind < 1 || kind > 11 || index < 0 || index > 65535 || result < 0 || result > 2 || !(mp >= 0 && mp <= 9999) ||
      !wr_order_ok(order))
    m3ApiTrap("hod.claim_skill: kind 1-11, index 0-65535, result 0-2, mp_cost 0-9999, order within 1000000");
  int owner = rules_row_owner(kind, index);
  if (owner >= 0 && owner != wm->mod->index) m3ApiTrap("hod.claim_skill: another mod's added row");
  bool bad = false, full = false;
  uint64_t p = wr_player(wp, &bad);
  if (bad) m3ApiReturn(0);
  uint64_t h = rules_claim(*wm->mod, kind, index, p, (uint8_t)result, (float)mp, order, &full);
  m3ApiReturn(h ? wasm_handle(h) : 0);
}

m3ApiRawFunction(wapi_damage_rule) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wt);
  m3ApiGetArg(int32_t, elements);
  m3ApiGetArg(int32_t, status);
  m3ApiGetArg(int32_t, op);
  m3ApiGetArg(double, value);
  m3ApiGetArg(int32_t, strip);
  m3ApiGetArg(double, seconds);
  m3ApiGetArg(int32_t, order);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  bool vok = op == DO_SCALE ? value >= 0 && value <= 1e6 : op == DO_SET ? value >= 0 && value <= 1e9 : true;
  if (!wt || op < 0 || op > 3 || !vok || (op == DO_NONE && !(strip & (int32_t)kStatusMask)) || !wr_seconds_ok(seconds) ||
      !wr_order_ok(order))
    m3ApiTrap("hod.damage_rule: a target, op 0-3 (0 needs strip), scale 0-1e6 / set 0-1e9, seconds 0 or 1/60 s-1 year");
  bool bad = false;
  DamageRule d = {};
  d.target = wr_player(wt, &bad);
  if (bad) m3ApiReturn(0);
  d.elements = (uint32_t)elements & kElementMask;
  d.status = (uint32_t)status & kStatusMask;
  d.op = (uint8_t)op;
  d.value = value;
  d.strip = (uint32_t)strip & kStatusMask;
  d.expires_ms = rule_expiry(seconds);
  d.order = order;
  uint64_t h = rules_damage(*wm->mod, d);
  m3ApiReturn(h ? wasm_handle(h) : 0);
}

m3ApiRawFunction(wapi_attack_rule) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, add);
  m3ApiGetArg(int32_t, hits);
  m3ApiGetArg(double, seconds);
  m3ApiGetArg(int32_t, order);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  uint32_t bits = (uint32_t)add & (kElementMask | kStatusMask);
  if (!wp || !bits || hits < 0 || hits > 1000000 || !wr_seconds_ok(seconds) || !wr_order_ok(order))
    m3ApiTrap("hod.attack_rule: a player, element bits, hits 0-1000000, seconds 0 or 1/60 s-1 year");
  bool bad = false;
  AttackRule a = {};
  a.player = wr_player(wp, &bad);
  if (bad) m3ApiReturn(0);
  a.add = bits;
  a.hits = hits;
  a.expires_ms = rule_expiry(seconds);
  a.order = order;
  uint64_t h = rules_attack(*wm->mod, a);
  m3ApiReturn(h ? wasm_handle(h) : 0);
}

m3ApiRawFunction(wapi_modifier) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, stat);
  m3ApiGetArg(int32_t, source);
  m3ApiGetArg(double, add);
  m3ApiGetArg(double, scale);
  m3ApiGetArg(double, seconds);
  m3ApiGetArg(int32_t, order);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  bool ab = stat == MS_ABILITY;
  if (stat < MS_MP_GAIN || stat > MS_LAST || (ab ? (source < 1 || source >= kAbilities) : (source < -1 || source > 4)) ||
      (stat != MS_MP_GAIN && !ab && source != -1) ||
      !(add >= -1e9 && add <= 1e9) || !(scale >= 0 && scale <= 1e6) || !wr_seconds_ok(seconds) || !wr_order_ok(order))
    m3ApiTrap("hod.modifier: stat 1 mp_gain (source -1-4), 2 str, 3 int, 4 def, 5 lck, 6 atk, 7 speed, 8 jump, 9 attack_speed, "
              "10 mp_regen, 11 air_jumps, 12 backdash, 13 kick, 14 can_kick, 15 air_backdash (source -1), 16 ability (source = the ability id 1-43), add within 1e9, scale 0-1e6, seconds 0 or 1/60 s-1 year");
  bool bad = false;
  Modifier x = {};
  x.player = wr_player(wp, &bad);
  if (bad) m3ApiReturn(0);
  x.stat = (uint8_t)stat;
  x.source = source < 0 ? kAnySource : (uint8_t)source;
  x.add = add;
  x.scale = scale;
  x.expires_ms = rule_expiry(seconds);
  x.order = order;
  uint64_t h = rules_modifier(*wm->mod, x);
  m3ApiReturn(h ? wasm_handle(h) : 0);
}

m3ApiRawFunction(wapi_set_modifier) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wh);
  m3ApiGetArg(double, add);
  m3ApiGetArg(double, scale);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  if (!(add >= -1e9 && add <= 1e9) || !(scale >= 0 && scale <= 1e6))
    m3ApiTrap("hod.set_modifier: add within 1e9, scale 0-1e6");
  uint64_t h = wh ? handle_of_wasm(wh) : 0;
  m3ApiReturn(h && rules_set_modifier(*wm->mod, h, true, add, true, scale) ? 1 : 0);
}

m3ApiRawFunction(wapi_modifier_limits) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wh);
  m3ApiGetArg(double, lo);
  m3ApiGetArg(double, hi);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  bool has_lo = lo == lo, has_hi = hi == hi;   // (NaN: no limit on that side)
  if ((has_lo && !(lo >= -1e9 && lo <= 1e9)) || (has_hi && !(hi >= -1e9 && hi <= 1e9)) || (has_lo && has_hi && lo > hi))
    m3ApiTrap("hod.modifier_limits: at_least / at_most within 1e9 (NaN: none), at_least not above at_most");
  uint64_t h = wh ? handle_of_wasm(wh) : 0;
  uint8_t set = (uint8_t)((has_lo ? 1 : 0) | (has_hi ? 2 : 0));
  m3ApiReturn(h && rules_limit_modifier(*wm->mod, h, set, (uint8_t)(3 & ~set), lo, hi) ? 1 : 0);
}

m3ApiRawFunction(wapi_withdraw) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wh);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  if (!wm_pay(runtime, kRuleCallCost)) m3ApiTrap(wm_pay_trap(runtime));
  uint64_t h = wh ? handle_of_wasm(wh) : 0;
  m3ApiReturn(h && rules_withdraw(*wm->mod, h) ? 1 : 0);
}

m3ApiRawFunction(wapi_rule_uses) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wh);
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  uint64_t h = wh ? handle_of_wasm(wh) : 0;
  int64_t n = h ? rules_uses(*wm->mod, h) : -1;
  m3ApiReturn(n < 0 ? -1 : n > INT32_MAX ? INT32_MAX : (int32_t)n);
}

// body_override / body_override_palette after their argument checks (pairs checked in memory): a trap message or 0
static const char* wr_body(IM3Runtime runtime, int32_t wp, int32_t palette, int32_t hide, const int32_t* pairs,
                           int32_t n, uint32_t palette_of, int32_t* out, const uint32_t* tint = nullptr,
                           int32_t ntint = 0, uint32_t tint_ms = 0) {
  WasmMod* wm = (WasmMod*)m3_GetUserData(runtime);
  *out = 0;
  if (!wm_pay(runtime, (uint64_t)kRuleCallCost + (uint64_t)n + (uint64_t)ntint)) return wm_pay_trap(runtime);
  bool bad = false;
  uint64_t p = wp ? wr_player(wp, &bad) : 0;
  if (!p || bad) return nullptr;
  int32_t from[kMaxBodyMap], to[kMaxBodyMap];
  for (int i = 0; i < n; i++) {
    int32_t f, t;
    memcpy(&f, (const uint8_t*)pairs + i * 8, 4);
    memcpy(&t, (const uint8_t*)pairs + i * 8 + 4, 4);
    if (f < 0 || f > 65535 || t < 0 || t > 65535) return "hod.body_override: frame numbers 0-65535";
    from[i] = f, to[i] = t;
  }
  *out = rules_body(*wm->mod, p, palette, hide != 0, from, to, n, palette_of, tint, ntint, tint_ms) ? 1 : 0;
  return nullptr;
}

m3ApiRawFunction(wapi_body_override) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, palette);
  m3ApiGetArg(int32_t, hide);
  m3ApiGetArgMem(const int32_t*, pairs);
  m3ApiGetArg(int32_t, n);
  if (n < 0 || n > kMaxBodyMap || palette < -1 || palette > 255)
    m3ApiTrap("hod.body_override: palette -1-255, 0-32 frame pairs");
  if (n) m3ApiCheckMem(pairs, (size_t)n * 8);
  int32_t out = 0;
  if (const char* e = wr_body(runtime, wp, palette, hide, pairs, n, 0, &out)) m3ApiTrap(e);
  m3ApiReturn(out);
}

// body_override_palette: body_override's arguments, then palette_of (ptr, len; len 0 = none)
m3ApiRawFunction(wapi_body_override_palette) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, palette);
  m3ApiGetArg(int32_t, hide);
  m3ApiGetArgMem(const int32_t*, pairs);
  m3ApiGetArg(int32_t, n);
  m3ApiGetArgMem(const char*, np);
  m3ApiGetArg(int32_t, nlen);
  if (n < 0 || n > kMaxBodyMap || palette < -1 || palette > 255)
    m3ApiTrap("hod.body_override: palette -1-255, 0-32 frame pairs");
  if (n) m3ApiCheckMem(pairs, (size_t)n * 8);
  if (nlen < 0 || nlen > 31) m3ApiTrap("hod.body_override: palette_of is a resource name, 1-31 printable bytes");
  if (nlen) m3ApiCheckMem(np, (size_t)nlen);
  if (nlen && !sprite_name_ok(np, (size_t)nlen))
    m3ApiTrap("hod.body_override: palette_of is a resource name, 1-31 printable bytes");
  uint32_t hash = nlen ? draw_name_hash(np, (size_t)nlen) : 0;
  int32_t out = 0;
  if (const char* e = wr_body(runtime, wp, palette, hide, pairs, n, hash, &out)) m3ApiTrap(e);
  m3ApiReturn(out);
}

// body_override_tint: body_override_palette's arguments, then the tint (colours ptr, count 0-8 (0: none), period in
// seconds 0.1-60; the period is checked only with 2 or more colours)
m3ApiRawFunction(wapi_body_override_tint) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, wp);
  m3ApiGetArg(int32_t, palette);
  m3ApiGetArg(int32_t, hide);
  m3ApiGetArgMem(const int32_t*, pairs);
  m3ApiGetArg(int32_t, n);
  m3ApiGetArgMem(const char*, np);
  m3ApiGetArg(int32_t, nlen);
  m3ApiGetArgMem(const int32_t*, colours);
  m3ApiGetArg(int32_t, nc);
  m3ApiGetArg(double, period);
  if (n < 0 || n > kMaxBodyMap || palette < -1 || palette > 255)
    m3ApiTrap("hod.body_override: palette -1-255, 0-32 frame pairs");
  if (n) m3ApiCheckMem(pairs, (size_t)n * 8);
  if (nlen < 0 || nlen > 31) m3ApiTrap("hod.body_override: palette_of is a resource name, 1-31 printable bytes");
  if (nlen) m3ApiCheckMem(np, (size_t)nlen);
  if (nlen && !sprite_name_ok(np, (size_t)nlen))
    m3ApiTrap("hod.body_override: palette_of is a resource name, 1-31 printable bytes");
  if (nc < 0 || nc > kMaxBodyTint) m3ApiTrap("hod.body_override: tint, 0-8 colours");
  if (nc > 1 && !(period >= 0.1 && period <= 60)) m3ApiTrap("hod.body_override: tint period 0.1-60 seconds");
  uint32_t tint[kMaxBodyTint] = {};
  if (nc) m3ApiCheckMem(colours, (size_t)nc * 4);
  for (int i = 0; i < nc; i++) {
    int32_t c;
    memcpy(&c, (const uint8_t*)colours + i * 4, 4);
    if (c < 0 || c > 0xFFFFFF) m3ApiTrap("hod.body_override: tint colours 0x000000-0xFFFFFF");
    tint[i] = (uint32_t)c;
  }
  uint32_t hash = nlen ? draw_name_hash(np, (size_t)nlen) : 0;
  int32_t out = 0;
  if (const char* e = wr_body(runtime, wp, palette, hide, pairs, n, hash, &out, tint, nc,
                              nc > 1 ? (uint32_t)(period * 1000 + 0.5) : 0))
    m3ApiTrap(e);
  m3ApiReturn(out);
}

