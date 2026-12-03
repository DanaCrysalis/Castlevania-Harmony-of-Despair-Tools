// bossrules.h: the engine kind boss_rules (docs/research/MULTI_BOSS.md §5): a level's Target tags at the stage start
// and the enemies that must all be beaten before the stage clears. The Mod Loader writes the rows from the installed
// chapters into HOD_FEATURE_DATA\kinds\boss_rules.txt; hub feature "boss-rules" (named by the loader when the file has
// rows). Hub builds (-DHOD_FEATURE_HUB=1) only. Nothing here knows an enemy, class or mod: rows name placements.
//
// The game's rules (static reading of v0.6.0, MULTI_BOSS.md §3-4): the spawn 0x8224C478 (r3 the placement's 16-byte
// name, r4 x px, r5 y px, r6 facing, r7 flags; returns the handle) makes the first enemy whose boss byte +236 is set
// the stage's boss: enemy manager [0x8291D8F4] +652. The HUD flow object (0x82479998, state +0x20) binds its one
// Target tag to +652 in state 8 and makes the camera pan (which reads +652 in its state 0); state 9 runs the pan and
// goes to 10 when it is done. The stage update 0x825950B0 clears the stage (flags |= 0x80, message 533 to the boss
// chest) when +652 is a live handle whose object's +467 is set.
//
// File ("kinds 1", then rows; x and y as the stage file's enemy record holds them, which the editor's placements
// keep: x = record x, the spawn gets x >> 1; y's low 14 bits, 0x2000 the sign):
//   tag <stage> <x> <y> <name>    the placement gets a Target tag in the intro (row order)
//   need <stage> <x> <y> <name>   the placement must be beaten (stale handle, +466 dying or +467 defeated)
//   tag:n / need:n, tag:h / need:h   the same, only on Normal / only on Hard (each difficulty has its own placements:
//                                 the game's difficulty byte GameData 0x82933588 +4036, 0 Normal, 1 Hard)
//   name "*": any name at that position (an enemy made from scratch, named at install)
//   gate <stage> <x> <y> <name> <id>   (gate:n / gate:h too; a file with gate rows starts "kinds 2") the placement is
//                                 one of the enemies enemy-switch group <id> (1-255) waits for (ENEMY_GATES.md)
// Enemy-switch groups (hooks on the game's own enemySwitch, vtable 821E6118; GIMMICK_PARAMS.md "enemySwitch"): the
// switch's parameter reader (8238F070, r6 the words) reads word 0 only; word 1 = 0x4547xxxx ("EG", id) marks the switch
// as group id's. Its update (8238F0A8) normally finds the nearest live enemy in its room (8224D840) and, once that
// handle is stale, +23 or +466, sets +260; its step (8238F288) then sends its linked gimmicks the trigger or on/off and
// tells the other players. For a group switch with rows in the running stage (this difficulty): the game's update is
// not run while any row's placement is unrecorded or not yet beaten (a row stays beaten once seen beaten this run); once
// all are, the update runs with +244 = 1 (searched) and +256 = 0 (its enemy gone), so the game's own code fires it. No
// rows in this stage: the game's own switch (the nearest enemy).
// What it does:
//   spawn       a placement matching a row of the running stage: the row keeps the handle (the latest spawn)
//   stage clear with need rows: until every one is beaten, the +652 holder's +467 reads 0 to the game's call; once
//               all are, the call sees a live +652 whose +467 is 1 (the holder, else for that call another live
//               object: a recorded one, an enemy of this run, a player); everything written is put back after
//   intro       a stage with rows and no tag recorded: +652 is 0 for the intro (the game's no-boss intro: no Target,
//               the pan goes to the player), so an untagged required boss stays secret;
//               with tag rows recorded: +652 is the first tag's handle when state 8 runs; when state 9 ends, the next
//               tag's handle goes in +652 and the state goes back to 8 (a new pan, the tag bound again); after the
//               last one +652 gets its own value back
#pragma once
#include "hubcore.h"
#include "gamecore.h"
namespace bossrules {
constexpr uint32_t kEnemyMgr = 0x8291D8F4, kStageList = 0x8291D9C8;
constexpr uint32_t kSlot = 652, kDying = 466, kBeaten = 467;
constexpr uint32_t kDifficulty = 0x82933588 + 4036;   // (GameData: 0 Normal, 1 Hard)
constexpr int kMaxRows = 256;
struct Row {
  bool need;              // (false: a tag row)
  int8_t diff;            // (-1 both difficulties, 0 Normal only, 1 Hard only)
  char stage[32];
  int32_t px, py;         // (what the spawn gets: x >> 1, y's low 14 bits sign-extended)
  char name[17];
  uint32_t handle;        // (the latest spawn's, 0 none; under g_lock)
  uint32_t gen;           // (the stage run it was recorded in)
  uint16_t gate;          // (a gate row's enemy-switch group 1-255; 0 tag and need rows)
  bool down;              // (a gate row: seen beaten in this run; under g_lock)
};
constexpr uint32_t kSwitchVtable = 0x821E6118;   // (enemySwitch's)
constexpr uint32_t kGateMagic = 0x4547;          // ("EG": word 1's high half)
// The Mod Loader looks for this text in the DLL before it writes gate rows or "switched" mirror tags (kinds.GATES_MARK)
static const char kGatesMark[] = "hodgates 1";
static Row g_rows[kMaxRows];
static int g_nrows;
static bool g_loaded, g_ok;
static SRWLOCK g_boot_lock = SRWLOCK_INIT, g_lock = SRWLOCK_INIT;
static volatile LONG g_logged_rec, g_logged_hold, g_logged_clear, g_logged_tag, g_logged_carry, g_logged_hud;

static int32_t spawn_x(uint32_t x) { return (int32_t)(int16_t)(uint16_t)x >> 1; }   // (lha, srawi 1)
static int32_t spawn_y(uint32_t y) {   // (the placer: low 14 bits; bit 0x2000 set: | 0xC000, then extsh)
  uint32_t v = y & 0x3FFF;
  if (y & 0x2000) v |= 0xC000;
  return (int32_t)(int16_t)(uint16_t)v;
}
static bool parse(const std::string& text, char* why, size_t whyn) {
  g_nrows = 0;
  size_t pos = 0;
  int line_no = 0;
  while (pos < text.size()) {
    size_t e = text.find('\n', pos);
    std::string ln = text.substr(pos, (e == std::string::npos ? text.size() : e) - pos);
    pos = e == std::string::npos ? text.size() : e + 1;
    line_no++;
    if (!ln.empty() && ln.back() == '\r') ln.pop_back();
    auto fail = [&](const char* w) { return snprintf(why, whyn, "line %d: %s", line_no, w), g_nrows = 0, false; };
    if (line_no == 1) {
      if (ln != "kinds 1" && ln != "kinds 2") return fail("the file does not start with \"kinds 1\" or \"kinds 2\"");
      continue;
    }
    if (ln.find_first_not_of(' ') == std::string::npos) continue;
    char k[8], st[40], nm[24];
    unsigned x = 0, y = 0, gid = 0;
    int n = 0;
    bool gate = !strncmp(ln.c_str(), "gate", 4);
    if (gate ? sscanf(ln.c_str(), "%7s %39s %u %u %23s %u %n", k, st, &x, &y, nm, &gid, &n) != 6
             : sscanf(ln.c_str(), "%7s %39s %u %u %23s %n", k, st, &x, &y, nm, &n) != 5)
      return fail("not \"tag|need[:n|:h] <stage> <x> <y> <name>\" or \"gate[:n|:h] <stage> <x> <y> <name> <id>\"");
    if ((size_t)n != ln.size()) return fail("a row has more fields");
    if (gate && (gid < 1 || gid > 255)) return fail("a gate row's id is 1-255");
    int8_t diff = -1;
    if (char* c = strchr(k, ':')) {
      if (!strcmp(c, ":n")) diff = 0;
      else if (!strcmp(c, ":h")) diff = 1;
      else return fail("a row's difficulty is :n or :h");
      *c = 0;
    }
    bool need = !strcmp(k, "need");
    if (!need && strcmp(k, "tag") && strcmp(k, "gate")) return fail("a row is tag, need or gate");
    if (strlen(st) > 31 || strlen(nm) > 16) return fail("a stage name is at most 31 characters, an enemy name 16");
    if (x > 0xFFFF || y > 0xFFFF) return fail("x and y are 0-65535 (the stage file's record)");
    if (g_nrows >= kMaxRows) return fail("more than 256 rows");
    Row& r = g_rows[g_nrows++];
    r = Row{};
    r.need = need;
    r.gate = (uint16_t)(gate ? gid : 0);
    r.diff = diff;
    snprintf(r.stage, sizeof r.stage, "%s", st);
    snprintf(r.name, sizeof r.name, "%s", nm);
    r.px = spawn_x(x);
    r.py = spawn_y(y);
  }
  if (!g_nrows) return snprintf(why, whyn, "the file has no rows"), false;
  return true;
}
static bool ready() {
  AcquireSRWLockExclusive(&g_boot_lock);
  if (!g_loaded) {
    g_loaded = true;
    std::string text;
    char why[200];
    int r = hub::kind_text("boss_rules.txt", text);
    if (r == 0) logf("kinds: boss_rules off (no boss_rules.txt)");
    else if (r < 0) logf("kinds: boss_rules off (boss_rules.txt can't be read or is over 1 MB)");
    else if (!parse(text, why, sizeof why)) logf("kinds: boss_rules off (boss_rules.txt %s)", why);
    else {
      int needs = 0, gates = 0;
      for (int i = 0; i < g_nrows; i++) needs += g_rows[i].need, gates += g_rows[i].gate != 0;
      logf("kinds: boss_rules on (%d tag rows, %d need rows, %d gate rows; %s)", g_nrows - needs - gates, needs, gates,
           kGatesMark);
      g_ok = true;
    }
  }
  bool ok = g_ok;
  ReleaseSRWLockExclusive(&g_boot_lock);
  return ok;
}
static bool boot() { return ready(); }   // (hub Spec::when of every row)

// the running stage's name (the stage list manager +12 into its list +0xCC/+0xD0, entry +0x10), "" between stages
static void stage_name(uint8_t* b, char* out, size_t n) {
  out[0] = 0;
  uint32_t mgr = gc::rd(b, kStageList);
  if (mgr < 0x10000 || !hubcore::block_ok(b, mgr, 0xD4)) return;
  uint32_t idx = gc::rd(b, mgr + 12), lo = gc::rd(b, mgr + 0xCC), hi = gc::rd(b, mgr + 0xD0);
  if (lo < 0x10000 || hi < lo || (hi - lo) / 4 > 256 || idx >= (hi - lo) / 4) return;
  uint32_t e = gc::rd(b, lo + 4 * idx), s = e >= 0x10000 && hubcore::block_ok(b, e, 0x14) ? gc::rd(b, e + 0x10) : 0;
  size_t i = 0;
  for (; s >= 0x10000 && i + 1 < n && hubcore::rd8(b, s + (uint32_t)i); i++) out[i] = (char)hubcore::rd8(b, s + (uint32_t)i);
  out[i] = 0;
}
// the stage run: bumped when the stage name changes. A replay or retry of the same stage keeps it: while the HUD is
// before its intro (state < 8, hud()) the rows' freed handles of the run before are forgotten, and each spawn
// overwrites its row's handle
static uint32_t g_gen = 1;
static char g_stage[32];
// the latest enemies spawned in the stage run (any placement): carriers for the clear when every recorded one is gone
constexpr int kRing = 64;
static uint32_t g_ring[kRing], g_ring_gen;
static int g_ring_n;

static bool beaten(uint8_t* b, uint32_t h) {
  uint32_t o = gc::entity_of(b, h);
  return !o || hubcore::rd8(b, o + kDying) || hubcore::rd8(b, o + kBeaten);
}

// 0x8224C478, the spawn: record a row's placement
static void spawn(const hub::Next& next, void* ctx, uint8_t* b) {
  uint32_t np = (uint32_t)reg(ctx, 3);
  int32_t x = (int32_t)(uint32_t)reg(ctx, 4), y = (int32_t)(uint32_t)reg(ctx, 5);
  char nm[17] = {};
  for (int i = 0; i < 16 && np >= 0x10000; i++) {
    nm[i] = (char)hubcore::rd8(b, np + (uint32_t)i);
    if (!nm[i]) break;
  }
  next(ctx, b);
  uint32_t h = (uint32_t)reg(ctx, 3);
  if (!h || !g_ok) return;
  char st[32];
  stage_name(b, st, sizeof st);
  if (!st[0]) return;
  AcquireSRWLockExclusive(&g_lock);
  if (strcmp(st, g_stage)) snprintf(g_stage, sizeof g_stage, "%s", st), g_gen++;
  if (g_ring_gen != g_gen) g_ring_gen = g_gen, g_ring_n = 0;
  g_ring[g_ring_n++ % kRing] = h;
  int hits = 0;
  for (int i = 0; i < g_nrows; i++) {
    Row& r = g_rows[i];
    if (r.px == x && r.py == y && (!strcmp(r.name, "*") || !strncmp(r.name, nm, 16)) && !strcmp(r.stage, st)) {
      if (r.gen != g_gen) r.down = false;   // (beaten in another stage run: not this one's; a retry: hud()'s reset)
      r.handle = h, r.gen = g_gen, hits++;
    }
  }
  ReleaseSRWLockExclusive(&g_lock);
  if (hits && !InterlockedExchange(&g_logged_rec, 1))
    logf("boss-rules: %s: placement %s (%d, %d) recorded (handle %08X)", st, nm, (int)x, (int)y, (unsigned)h);
}

// the rows of the running stage run: needs (recorded or not) and the recorded tags in row order
struct View {
  int rows, needs, needs_rec;   // (rows: this stage's rows on this difficulty)
  bool all_beaten;
  uint32_t live[kMaxRows];   // (recorded handles still live: carriers for the clear)
  int nlive;
  uint32_t tags[kMaxRows];
  int ntags;
};
static void view(uint8_t* b, View& v) {
  v = View{};
  char st[32];
  stage_name(b, st, sizeof st);
  v.all_beaten = true;
  if (!st[0]) return void(v.all_beaten = false);
  int diff = hubcore::rd8(b, kDifficulty);
  AcquireSRWLockShared(&g_lock);
  bool same = !strcmp(st, g_stage);
  for (int i = 0; i < g_nrows; i++) {
    const Row& r = g_rows[i];
    if (r.gate || strcmp(r.stage, st) || (r.diff >= 0 && r.diff != diff)) continue;   // (gate rows: switch groups only)
    v.rows++;
    bool rec = same && r.handle && r.gen == g_gen;
    if (r.need) {
      v.needs++;
      if (!rec) v.all_beaten = false;
      else {
        v.needs_rec++;
        if (!beaten(b, r.handle)) v.all_beaten = false;
      }
    } else if (rec && gc::entity_of(b, r.handle)) {
      v.tags[v.ntags++] = r.handle;
    }
    if (rec && gc::entity_of(b, r.handle)) v.live[v.nlive++] = r.handle;
  }
  ReleaseSRWLockShared(&g_lock);
}

// a live object to carry the clear for one call (its +467 set, then put back): a recorded one, else an enemy spawned
// in this stage run, else a player owner (gc::player_of: +8 bit 2 and a player at +0x924; a large object)
static uint32_t carrier(uint8_t* b, const View& v) {
  if (v.nlive) return v.live[0];
  AcquireSRWLockShared(&g_lock);
  uint32_t found = 0;
  if (g_ring_gen == g_gen)
    for (int i = 0; i < kRing && i < g_ring_n && !found; i++)
      if (gc::entity_of(b, g_ring[i])) found = g_ring[i];
  ReleaseSRWLockShared(&g_lock);
  if (found) return found;
  uint32_t m = gc::rd(b, gc::kEntityManager), t = m ? gc::rd(b, m + 0xAC) : 0, e = m ? gc::rd(b, m + 0xB0) : 0;
  if (!t || e < t || e - t > 65536 * 16) return 0;
  for (uint32_t a = t; a + 16 <= e; a += 16) {
    uint32_t h = gc::rd(b, a), o = gc::rd(b, a + 4);
    if (h && o >= 0x10000 && gc::entity_of(b, h) == o && gc::player_of(b, o) >= 0x10000) return h;
  }
  return 0;
}

// 0x825950B0, the stage update (r3 the stage object): the clear waits for every need row
static void stage_update(const hub::Next& next, void* ctx, uint8_t* b) {
  View v;
  view(b, v);
  uint32_t mgr = gc::rd(b, kEnemyMgr);
  if (!v.needs || mgr < 0x10000) return next(ctx, b);
  uint32_t slot = gc::rd(b, mgr + kSlot), obj = gc::entity_of(b, slot);
  if (!v.all_beaten) {
    if (obj && hubcore::rd8(b, obj + kBeaten)) {
      hubcore::wr8(b, obj + kBeaten, 0);
      next(ctx, b);
      hubcore::wr8(b, obj + kBeaten, 1);
      if (!InterlockedExchange(&g_logged_hold, 1))
        logf("boss-rules: the boss slot's holder is beaten; the clear waits (%d of %d required recorded)", v.needs_rec, v.needs);
      return;
    }
    return next(ctx, b);
  }
  if (!InterlockedExchange(&g_logged_clear, 1)) logf("boss-rules: every required enemy is beaten (%d): the stage clears", v.needs);
  if (obj) {
    uint8_t was = hubcore::rd8(b, obj + kBeaten);
    if (!was) hubcore::wr8(b, obj + kBeaten, 1);
    next(ctx, b);
    if (!was) hubcore::wr8(b, obj + kBeaten, 0);
    return;
  }
  uint32_t carry = carrier(b, v), co = gc::entity_of(b, carry);
  if (!co) {
    if (!InterlockedExchange(&g_logged_carry, 1))
      logf("boss-rules: every required enemy is gone and no live object can carry the clear");
    return next(ctx, b);
  }
  uint8_t was = hubcore::rd8(b, co + kBeaten);
  gc::wr(b, mgr + kSlot, carry);
  hubcore::wr8(b, co + kBeaten, 1);
  next(ctx, b);
  if (gc::entity_of(b, carry) == co) hubcore::wr8(b, co + kBeaten, was);   // (unless the call freed it)
  if (gc::rd(b, mgr + kSlot) == carry) gc::wr(b, mgr + kSlot, slot);
}

// 0x82479998, the HUD flow (r3 the HUD object; state +0x20): one pan and Target tag per tag row
static uint32_t g_hud, g_orig, g_seq_gen, g_wrote, g_intro_hud;
static bool g_ended;   // (g_intro_hud passed the stage's end)   // (g_wrote: what the slot was given)
static int g_idx = -1;   // (the tag shown now; -1 not in the sequence)
static bool g_seq_done;
// the slot for the intro: given a value, and its own value back only if nothing else (the game) changed it since
static void give(uint8_t* b, uint32_t mgr, uint32_t v) { gc::wr(b, mgr + kSlot, v), g_wrote = v; }
static void restore(uint8_t* b, uint32_t mgr) {
  if (gc::rd(b, mgr + kSlot) == g_wrote) gc::wr(b, mgr + kSlot, g_orig);
}
static void hud(const hub::Next& next, void* ctx, uint8_t* b) {
  uint32_t h = (uint32_t)reg(ctx, 3);
  uint32_t st = h >= 0x10000 ? gc::rd(b, h + 0x20) : 0xFFFFFFFF;
  uint32_t mgr = gc::rd(b, kEnemyMgr);
  if (st > 22 || mgr < 0x10000) return next(ctx, b);
  // A run before its intro: the run before's freed handles are not "beaten" now. Once this HUD reached its intro, only
  // again after it passed the stage's end (state >= 13: clear, results; a retry reusing the object), not on a drop
  // below 8 during play. (Static reading only; owed check MB-7.)
  if (h != g_intro_hud) g_ended = false;
  if (st >= 13 && h == g_intro_hud) g_ended = true;
  if (st >= 8 && st < 13) g_intro_hud = h, g_ended = false;
  if (st < 8 && (h != g_intro_hud || g_ended)) {
    AcquireSRWLockExclusive(&g_lock);
    for (int i = 0; i < g_nrows; i++) {
      if (g_rows[i].handle && !gc::entity_of(b, g_rows[i].handle)) g_rows[i].handle = 0;
      g_rows[i].down = false;   // (a new run: its gate enemies are not beaten yet)
    }
    ReleaseSRWLockExclusive(&g_lock);
  }
  if (st < 8 || h != g_hud) {   // (before the intro, or another HUD: a new run)
    if (g_idx >= 0) restore(b, mgr);   // (the HUD before left mid-intro too: restore() keeps a value the game wrote)
    g_hud = h, g_idx = -1, g_seq_done = false;
  }
  if (st == 8 && g_idx < 0 && !g_seq_done) {
    View v;
    view(b, v);
    if (v.ntags || v.rows) {   // (a level with rows: only its tagged placements get the Target; none: no tag)
      g_orig = gc::rd(b, mgr + kSlot);
      g_idx = 0;
      g_seq_gen = g_gen;
      give(b, mgr, v.ntags ? v.tags[0] : 0);   // (0: the game's own no-boss intro, a pan to the player)
      if (!InterlockedExchange(&g_logged_tag, 1)) logf("boss-rules: intro with %d Target tags", v.ntags);
    }
  }
  next(ctx, b);
  if (g_idx < 0) return;
  uint32_t st2 = gc::rd(b, h + 0x20);
  if (st == 9 && st2 == 10) {   // (a pan ended: the next tag, or the slot's own value back)
    View v;
    view(b, v);
    int k = g_idx + 1;
    if (k < v.ntags && g_seq_gen == g_gen) {
      g_idx = k;
      give(b, mgr, v.tags[k]);
      gc::wr(b, h + 0x20, 8);
      return;
    }
    restore(b, mgr);
    g_idx = -1, g_seq_done = true;
    return;
  }
  if (st2 != 8 && st2 != 9) {   // (left the intro another way: the slot's own value back)
    restore(b, mgr);
    g_idx = -1, g_seq_done = true;
    if (!InterlockedExchange(&g_logged_hud, 1)) logf("boss-rules: the intro left state 8/9 for %u: tags stopped", (unsigned)st2);
  }
}

// ---- enemy-switch groups (gate rows)
constexpr int kMaxSwitches = 128;   // (group switches recorded at once; full: the oldest record gives way)
static uint32_t g_sw[kMaxSwitches];
static uint8_t g_sw_gate[kMaxSwitches];
static int g_nsw, g_sw_next;
static SRWLOCK g_sw_lock = SRWLOCK_INIT;
static volatile LONG g_logged_sw, g_logged_open, g_logged_nogate, g_logged_swfull;

static int gate_of(uint32_t o) {   // (the recorded switch's group, 0 none)
  AcquireSRWLockShared(&g_sw_lock);
  int g = 0;
  for (int i = 0; i < g_nsw && !g; i++)
    if (g_sw[i] == o) g = g_sw_gate[i];
  ReleaseSRWLockShared(&g_sw_lock);
  return g;
}
static void record_switch(uint32_t o, int g) {
  AcquireSRWLockExclusive(&g_sw_lock);
  int i = 0;
  while (i < g_nsw && g_sw[i] != o) i++;
  bool full = false;
  if (i < g_nsw) {
    if (g) g_sw_gate[i] = (uint8_t)g;
    else --g_nsw, g_sw[i] = g_sw[g_nsw], g_sw_gate[i] = g_sw_gate[g_nsw];   // (a stock switch now: off the list)
  } else if (g) {
    if (g_nsw < kMaxSwitches) g_sw[g_nsw] = o, g_sw_gate[g_nsw] = (uint8_t)g, g_nsw++;
    else g_sw[g_sw_next] = o, g_sw_gate[g_sw_next] = (uint8_t)g, g_sw_next = (g_sw_next + 1) % kMaxSwitches, full = true;
  }
  ReleaseSRWLockExclusive(&g_sw_lock);
  if (full && !InterlockedExchange(&g_logged_swfull, 1))
    logf("boss-rules: %d enemy-switch groups recorded: older records give way to new ones", kMaxSwitches);
}

// 0x8238F070, enemySwitch's parameter reader (r3 the object, r6 its words): the game's reader, then the switch recorded
// as a group's (word 1 = "EG" + id) or cleared. Every enemySwitch runs it when it is set up, so a reused address is
// recorded again then. (A stock switch has one word: word 1 is the next bytes of the stage's gimmick data; it counts
// only with "EG" in its high half and an id that has rows in the running stage.)
static void switch_params(const hub::Next& next, void* ctx, uint8_t* b) {
  uint32_t o = (uint32_t)reg(ctx, 3), w = (uint32_t)reg(ctx, 6);
  next(ctx, b);
  if (!o || !g_ok) return;
  uint32_t w1 = w >= 0x10000 ? gc::rd(b, w + 4) : 0;
  int g = (w1 >> 16) == kGateMagic && (w1 & 0xFFFF) >= 1 && (w1 & 0xFFFF) <= 255 ? (int)(w1 & 0xFFFF) : 0;
  record_switch(o, g);
  if (g && !InterlockedExchange(&g_logged_sw, 1)) logf("boss-rules: an enemy switch of group %d was set up", g);
}

// a gate enemy is beaten: its handle stale, or the object +23 (the switch's own test), +466 dying or +467 defeated
static bool gate_beaten(uint8_t* b, uint32_t h) {
  uint32_t o = gc::entity_of(b, h);
  return !o || hubcore::rd8(b, o + 23) || hubcore::rd8(b, o + kDying) || hubcore::rd8(b, o + kBeaten);
}

// 0x8238F0A8, enemySwitch's update (r3 the object): a group switch waits for its rows (see the top)
static void switch_update(const hub::Next& next, void* ctx, uint8_t* b) {
  uint32_t o = (uint32_t)reg(ctx, 3);
  int g = o >= 0x10000 && gc::rd(b, o) == kSwitchVtable ? gate_of(o) : 0;
  if (!g || hubcore::rd8(b, o + 260)) return next(ctx, b);   // (a stock switch, or fired already: the game's)
  char st[32];
  stage_name(b, st, sizeof st);
  if (!st[0]) return next(ctx, b);
  int diff = hubcore::rd8(b, kDifficulty), rows = 0, down = 0;
  AcquireSRWLockExclusive(&g_lock);
  bool same = !strcmp(st, g_stage);
  for (int i = 0; i < g_nrows; i++) {
    Row& r = g_rows[i];
    if (r.gate != g || strcmp(r.stage, st) || (r.diff >= 0 && r.diff != diff)) continue;
    rows++;
    bool rec = same && r.handle && r.gen == g_gen;
    if (rec && !r.down && gate_beaten(b, r.handle)) r.down = true;
    down += rec && r.down;
  }
  ReleaseSRWLockExclusive(&g_lock);
  if (!rows) {   // (no enemies listed for this group here: the game's own switch, the nearest enemy)
    if (!InterlockedExchange(&g_logged_nogate, 1))
      logf("boss-rules: %s: enemy switch group %d has no enemies in this stage: it watches the nearest enemy", st, g);
    return next(ctx, b);
  }
  if (down < rows) return;   // (waiting: the game's search and its 10 s give-up never run)
  hubcore::wr8(b, o + 244, 1);   // (searched)
  gc::wr(b, o + 256, 0);         // (its enemy gone: the game's own code sets +260 and its step fires it)
  next(ctx, b);
  if (hubcore::rd8(b, o + 260) && !InterlockedExchange(&g_logged_open, 1))
    logf("boss-rules: %s: enemy switch group %d fires: its %d enemies are beaten", st, g, rows);
}
}  // namespace bossrules
