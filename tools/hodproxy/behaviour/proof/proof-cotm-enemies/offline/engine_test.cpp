// The scripted CotM enemies in the real behaviour engine (COTM_ENEMIES_BEHAVIOUR_PLAN part G): the folder the Mod
// Loader writes at Start (write_mod.py: make_hodmods.cotm_behaviour through behaviourmod.write_mods) loaded by the
// engine's own load_mods against a mock game (a stage with a floor, ledges, walls and a ceiling; stand-ins the exe
// moves by the velocity the scripts set; shots made from the scripts' requests), then driven as the proxy drives it
// (features.h behaviour_enemy_think: think, the dying answer and its sequence; the shot think; part D2's souls and
// Lightning Orb: the skill factory's shots, a mock R. Zombie soul template). The checks follow Dana's compiled modules
// (tools/cotmmodule/src) number for number. By Dana (danacrysalis), ported with permission.
// usage: engine_test.exe <the folder holding behaviour\cotm-enemies>
#include <windows.h>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#include "../../../bh_thread.h"
#include "../../../bh_engine.h"

using namespace bh;
static int g_fail = 0, g_ok = 0;
#define CHECK(c, what)                                \
  do {                                                \
    if (c) {                                          \
      g_ok++;                                         \
      printf("ok    %s\n", what);                     \
    } else {                                          \
      g_fail++;                                       \
      printf("FAIL  %s (line %d)\n", what, __LINE__); \
    }                                                 \
  } while (0)

static std::string g_log;
static void sink(const char* line) {
  g_log += line;
  g_log += "\n";
}
static uint8_t g_fake_base[16];
static int g_ctx_tag;
static const double kDt = 1.0 / 60;

// ---- the stage: floor at y 1184; around Cerberus's arena (x0 2000) ledges at 80 and 160 px up on both sides; walls
// 230 px out from 2000 and at x 300 / 1300 for the others; a ceiling 300 px above the floor
static const int kFloor = 1184, kX0 = 2000;
static bool in_ledge(int x, int y, int* top) {
  const int tops[2] = {kFloor - 80, kFloor - 160};
  bool side = (x >= kX0 - 200 && x <= kX0 - 100) || (x >= kX0 + 100 && x <= kX0 + 200);
  if (!side) return false;
  for (int t : tops)
    if (y > t && y <= t + 8) return *top = t, true;
  return false;
}
static int floor_push(int x, int y) {
  int top = 0;
  if (in_ledge(x, y, &top)) return -(y - top);
  return y > kFloor ? -(y - kFloor) : 0;
}
static bool wall_at(int x, int y) {
  (void)y;
  if (x >= kX0 - 600) return x <= kX0 - 230 || x >= kX0 + 230;
  return x <= 300 || x >= 1300;
}
static int g_probes;
static bool mock_call(void*, uint8_t* base, GameFn fn, const uint64_t* a, int n, const double*, uint64_t* r3, double*) {
  if (base != g_fake_base || n < 2 || !r3) return false;
  int x = (int32_t)(uint32_t)a[0], y = (int32_t)(uint32_t)a[1];
  g_probes++;
  switch (fn) {
    case GF_FLOOR_PUSH: *r3 = (uint32_t)floor_push(x, y); return true;
    case GF_CEILING_PUSH: *r3 = y < kFloor - 300 ? 5u : 0u; return true;
    case GF_WALL_LEFT:
    case GF_WALL_RIGHT: *r3 = wall_at(x, y) ? 1u : 0u; return true;
    default: return false;
  }
}
static std::vector<std::string> g_cues;
static int mock_sound(void*, uint8_t* base, const char* cue, double, double) {
  if (base != g_fake_base) return -1;
  g_cues.push_back(cue);
  return 1;
}
static int count_cue(const char* cue) {
  int k = 0;
  for (auto& c : g_cues) k += c == cue;
  return k;
}

// ---- the stand-ins
struct FakeE {
  uint32_t guest;
  int decl;
  double f[EF_COUNT];
  double mvx, mvy;
  int moves, kills;
  bool walker;   // (the floor walker: the exe keeps it on the floor, walls stop it)
};
static FakeE g_e[3];
static FakeE* fake_e(uint32_t g) {
  for (auto& e : g_e)
    if (e.guest == g) return &e;
  return nullptr;
}
static int mock_enemy_decl(uint8_t* base, uint32_t s) {
  FakeE* e = base == g_fake_base ? fake_e(s) : nullptr;
  return e ? e->decl : -1;
}
static bool mock_enemy_field(uint8_t* base, uint32_t s, int field, double* out) {
  FakeE* e = base == g_fake_base ? fake_e(s) : nullptr;
  if (!e || field < 0 || field >= EF_COUNT) return false;
  *out = e->f[field];
  return true;
}
static bool mock_enemy_op(uint8_t* base, uint32_t s, int op, double a, double b) {
  FakeE* e = base == g_fake_base ? fake_e(s) : nullptr;
  if (!e || e->decl < 0) return false;
  if (op == EO_MOVE) e->mvx = a, e->mvy = b, e->moves++;
  else if (op == EO_KILL) e->kills++;
  else return false;
  return true;
}

// ---- the shots the requests make
// (spec v0.30 D: the shots' state and dir are catalogued names, read by field code; kept here in two extra slots)
enum { SF_DIR = SF_COUNT, SF_STATE, SF_NAMED_END };
struct FakeS {
  uint32_t guest, owner;
  int decl;
  EnemyShotReq r;
  double f[SF_NAMED_END];
  bool ended;
  int frames;
  // part D2 (template zombie_soul): the factory's (kind, id) when spawned, the shot's own mode (SO_MODE), the "end
  // now" swallow (SO_KEEP), the template's timer and limit (3 + 0.25 level s)
  uint32_t kind, sid;
  bool spawned, keep;
  int mode;
  double timer, limit;
};
static std::vector<FakeS> g_s;
static uint32_t g_next_shot = 0x50000000;
static int g_decl_small, g_decl_bomb, g_decl_cshot, g_decl_wsoul, g_decl_csoul, g_decl_orb, g_decl_bsoul;
static int g_spawns;   // (hod.spawn_shot's factory calls)
static FakeS* fake_s(uint32_t g) {
  for (auto& s : g_s)
    if (s.guest == g) return &s;
  return nullptr;
}
static bool mock_enemy_shot(void*, uint8_t* base, uint32_t standin, const EnemyShotReq& r) {
  FakeE* e = base == g_fake_base ? fake_e(standin) : nullptr;
  if (!e || e->decl < 0) return false;
  FakeS s{};
  s.guest = g_next_shot++;
  s.owner = standin;
  s.r = r;
  s.decl = r.category == 8 ? (r.id == 26 ? g_decl_orb : -1)
           : r.id == 0x4050 ? g_decl_small : r.id == 0x4007 ? g_decl_bomb : r.id == 0x4068 ? g_decl_cshot : -1;
  s.f[SF_X] = r.x, s.f[SF_Y] = r.y, s.f[SF_MARKER] = r.marker, s.f[SF_OWNER] = standin;
  g_s.push_back(s);
  return true;
}
static int mock_shot_decl(uint8_t* base, uint32_t w) {
  FakeS* s = base == g_fake_base ? fake_s(w) : nullptr;
  return s ? s->decl : -1;
}
static bool mock_shot_field(uint8_t* base, uint32_t w, int field, double* out) {
  FakeS* s = base == g_fake_base ? fake_s(w) : nullptr;
  if (!s || s->decl < 0 || field < 0) return false;
  uint8_t t = 0;
  if (field == tmpl_field_code("dir", 3, true, &t)) field = SF_DIR;
  else if (field == tmpl_field_code("state", 5, true, &t)) field = SF_STATE;
  else if (field >= SF_COUNT) return false;
  *out = s->f[field];
  return true;
}
static bool mock_shot_op(uint8_t* base, uint32_t w, int op, double a, double b) {
  FakeS* s = base == g_fake_base ? fake_s(w) : nullptr;
  if (!s || s->decl < 0 || s->ended) return false;
  bool soul = s->decl == g_decl_wsoul || s->decl == g_decl_csoul || s->decl == g_decl_orb || s->decl == g_decl_bsoul;
  if (op == SO_MOVE) s->f[SF_VX] = a, s->f[SF_VY] = b;
  else if (op == SO_END) s->ended = true;
  else if (op == SO_PLACE) s->f[SF_X] = a, s->f[SF_Y] = b;
  else if (op == SO_KEEP && soul) s->keep = a != 0;
  else if (op == SO_MODE) s->mode = (int)a;
  else return false;
  return true;
}
// a soul's or spell's shot, as the skill factory makes it (owner: a player's or an enemy's object)
static FakeS& add_soul(int decl, uint32_t owner, bool player, double x, double y, int dir, int level, uint32_t kind,
                       uint32_t sid) {
  FakeS s{};
  s.guest = g_next_shot++;
  s.owner = owner;
  s.decl = decl;
  s.kind = kind, s.sid = sid;
  s.f[SF_X] = x, s.f[SF_Y] = y, s.f[SF_DIR] = dir, s.f[SF_LEVEL] = level, s.f[SF_STATE] = 1;
  s.f[player ? SF_CASTER : SF_OWNER] = owner;
  if (!player) s.f[SF_CASTER] = owner;
  s.limit = 3 + 0.25 * level;
  g_s.push_back(s);
  return g_s.back();
}
static uint32_t mock_spawn_shot(void*, uint8_t* base, uint32_t from, const ShotSpawn& r) {
  FakeS* f = base == g_fake_base ? fake_s(from) : nullptr;
  if (!f) return 0;
  int decl = r.kind == 8 && r.id == 26 ? g_decl_orb : r.kind == 0 && r.id == 117 ? g_decl_csoul : -1;
  bool player = f->f[SF_OWNER] == 0;
  uint32_t owner = f->owner;
  FakeS& s = add_soul(decl, owner, player, r.x, r.y, r.dir, (int)r.level, r.kind, r.id);
  s.spawned = true;
  g_spawns++;
  return s.guest;
}

// ---- one frame: the enemies' thinks (alive ones, or the sequence's), the shots', then the exe's moves
static void think(FakeE& e) {
  GameScope scope(&g_ctx_tag, g_fake_base);
  ev_enemy_think(e.guest, e.decl, kDt);
}
static void move_enemy(FakeE& e) {
  double nx = e.f[EF_X] + e.mvx * kDt, ny = e.f[EF_Y] + e.mvy * kDt;
  if (e.walker) {
    if (wall_at((int)nx, (int)ny - 16)) nx = e.f[EF_X];
    if (ny > kFloor) ny = kFloor;
  }
  e.f[EF_X] = nx, e.f[EF_Y] = ny, e.f[EF_VX] = e.mvx, e.f[EF_VY] = e.mvy;
}
static void shots_frame() {
  size_t n = g_s.size();   // (shots made this frame think from the next one)
  for (size_t i = 0; i < n; i++) {
    FakeS& s = g_s[i];
    if (s.ended) continue;
    if (s.decl == g_decl_small) {   // the falling body's own update first (beside): fall 588 px/s^2 up to 300, land
      double& vy = s.f[SF_VY];
      if (s.f[SF_Y] < kFloor) vy = std::fmin(vy + 588 * kDt, 300);
      else vy = 0, s.f[SF_Y] = kFloor;
    }
    bool beside = s.decl >= 0 && (s.mode ? s.mode == 1 : !g_enemy_decls[s.decl].instead);
    if (s.decl == g_decl_wsoul && beside) {   // the R. Zombie soul's update (beside): fall 640 px/s^2, walk 60 px/s
      s.timer += kDt;
      double& st = s.f[SF_STATE];
      if (st == 1) {
        s.f[SF_VY] += 640 * kDt;
        if (s.f[SF_Y] >= kFloor) st = 2, s.f[SF_Y] = kFloor, s.f[SF_VY] = 0;
      }
      if (st == 2) s.f[SF_VX] = s.f[SF_DIR] * 60;
      if (s.timer > s.limit) {   // (its own end: past its limit)
        s.ended = true;
        continue;
      }
    }
    {
      GameScope scope(&g_ctx_tag, g_fake_base);
      ev_shot_think(s.guest, s.decl, kDt);
    }
    FakeS& t = g_s[i];   // (the vector may have grown)
    t.frames++;
    t.f[SF_X] += t.f[SF_VX] * kDt, t.f[SF_Y] += t.f[SF_VY] * kDt;
    if ((t.decl == g_decl_small || t.decl == g_decl_wsoul) && t.f[SF_Y] > kFloor) t.f[SF_Y] = kFloor;
  }
}
static void frame(std::initializer_list<int> who) {
  ev_frame_mark();
  for (int i : who) think(g_e[i]);
  shots_frame();
  for (int i : who) move_enemy(g_e[i]);
}
static int dying(FakeE& e) {   // the proxy's death start: the answer, then the sequence's frames
  e.f[EF_ALIVE] = 0, e.f[EF_HP] = 0;
  GameScope scope(&g_ctx_tag, g_fake_base);
  return ev_enemy_dying(e.guest, e.decl);
}
static void sequence(FakeE& e, int n, int who) {
  for (int k = n; k >= 1; k--) {
    e.f[EF_DEATH_TICKS] = k;
    ev_frame_mark();
    think(e);
    shots_frame();
    move_enemy(e);
  }
  e.f[EF_DEATH_TICKS] = 0;
  (void)who;
}
static bool hurt(FakeE& e, bool* absorb) {
  double amt = 1;
  uint32_t bits = 0;
  bool cancel = false;
  *absorb = false;
  GameScope scope(&g_ctx_tag, g_fake_base);
  return ev_hurt(e.guest, K_ENEMY, 0, K_NONE, &amt, &bits, &cancel, absorb);
}
static void place(FakeE& e, uint32_t guest, int decl, double x, double y, double tx, double ty, bool walker) {
  e = FakeE{};
  e.guest = guest, e.decl = decl, e.walker = walker;
  e.f[EF_X] = x, e.f[EF_Y] = y, e.f[EF_FACING] = -1, e.f[EF_HP] = 10, e.f[EF_HP_MAX] = 10, e.f[EF_ALIVE] = 1;
  e.f[EF_TARGET_X] = tx, e.f[EF_TARGET_Y] = ty;
}
static std::vector<FakeS*> shots_of(uint32_t owner, uint32_t id, int marker = -1) {
  std::vector<FakeS*> out;
  for (auto& s : g_s)
    if (s.owner == owner && s.r.id == id && (marker < 0 || (int)s.r.marker == marker)) out.push_back(&s);
  return out;
}
static LoadedMod* find(const char* id) {
  for (int i = 0; i < g_nmods; i++)
    if (!strcmp(g_mods[i]->mod.id, id)) return g_mods[i];
  return nullptr;
}
static bool has(const char* s) { return g_log.find(s) != std::string::npos; }

// ---- the Poison Worm
static void test_worm(LoadedMod* m) {
  const uint32_t W = 0x40001000;
  FakeE& e = g_e[0];
  place(e, W, enemy_decl_of_id(m->mod.index, "pworm"), 700, 900, 2000, 900, false);   // (the player far right, level)
  g_s.clear();
  double min_x = 1e9, max_x = -1e9;
  bool creep = true;
  for (int i = 0; i < 60 * 20; i++) {
    frame({0});
    min_x = std::fmin(min_x, e.f[EF_X]), max_x = std::fmax(max_x, e.f[EF_X]);
    if (std::fabs(std::fabs(e.mvx) - 7.5) > 1e-9 || e.mvy != 0) creep = false;
  }
  CHECK(creep, "worm: creeps at 7.5 px/s, never flies");
  CHECK(max_x <= 700 + 32 + 0.2 && max_x > 700 + 31 && min_x >= 700 - 0.2, "worm: within 32 px of its home, toward the player");
  CHECK(g_s.empty(), "worm: no small worms while the player is level with it");
  // the player below and near: bursts of 4, at most 12 of its shots within their 20 s
  e.f[EF_TARGET_X] = e.f[EF_X] + 40, e.f[EF_TARGET_Y] = 900 + 100;
  std::vector<int> at;   // (the frame of each release)
  for (int i = 0; i < 60 * 19; i++) {
    frame({0});
    while (shots_of(W, 0x4050).size() > at.size()) at.push_back(i);
    e.f[EF_TARGET_X] = e.f[EF_X] + 40;
  }
  auto worms = shots_of(W, 0x4050);
  CHECK(worms.size() == 12, "worm: 12 small worms within 19 s (the cap of 12 live shots)");
  bool fields = !worms.empty();
  for (auto* s : worms) {
    double dy = s->r.y - 900;
    fields = fields && s->r.category == 11 && s->r.attributes == 0x40004042u && std::fabs(s->r.power - 0.6) < 1e-9 &&
             s->r.marker <= 1 && dy >= 24 - 1e-9 && dy <= 28 + 1e-9;
  }
  CHECK(fields, "worm: requests (11, 0x4050), poison 0x40004042, power 0.6, marker 0/1, 24-28 px below");
  // bursts: four releases 20-40 frames apart, then 210 frames to the next burst
  bool bursts = at.size() == 12;
  for (size_t k = 1; bursts && k < at.size(); k++) {
    int gap = at[k] - at[k - 1];
    bursts = k % 4 == 0 ? gap >= 209 && gap <= 212 : gap >= 19 && gap <= 41;
  }
  CHECK(bursts, "worm: bursts of 4, 20-40 frames apart, 210 frames between bursts");
  // a small worm: crawls at 9.375 px/s by its marker, turns at a wall, ends after 20 s
  FakeS* crawler = nullptr;
  for (auto& s : g_s)   // (the youngest: it has the most of its 20 s left)
    if (s.r.id == 0x4050 && s.r.marker == 1 && !s.ended) crawler = &s;
  if (crawler) {
    uint32_t g = crawler->guest;
    crawler->f[SF_X] = 320, crawler->f[SF_Y] = kFloor;   // (near the wall at 300, crawling left)
    crawler->frames = 0;
    double vx_first = 0;
    bool turned = false;
    for (int i = 0; i < 60 * 3; i++) {
      frame({});
      FakeS* t = fake_s(g);
      if (i == 0) vx_first = t->f[SF_VX];
      if (t->f[SF_VX] > 9) turned = true;
    }
    CHECK(std::fabs(vx_first + 9.375) < 1e-9, "small worm: marker 1 crawls left at 9.375 px/s");
    CHECK(turned, "small worm: turns at a wall");
  } else {
    CHECK(false, "small worm: one crawling left");
  }
  int live = 0;
  for (int i = 0; i < 60 * 21; i++) frame({});
  for (auto& s : g_s) live += s.r.id == 0x4050 && !s.ended;
  CHECK(live == 0, "small worms: every one ends by its 20 s");
  // a hit: absorbed (the Bat's flight), three chunks at the next think
  g_s.clear();
  e.f[EF_TARGET_Y] = 900;   // (no releases now)
  bool absorb = false;
  hurt(e, &absorb);
  frame({0});
  auto chunks = shots_of(W, 0x4050);
  bool chunk_ok = chunks.size() == 3;
  for (auto* s : chunks) chunk_ok = chunk_ok && (s->r.marker == 2 || s->r.marker == 3) && s->r.attributes == 0x40000000u;
  CHECK(absorb, "worm: a hit is absorbed (no Bat flight)");
  CHECK(chunk_ok, "worm: a hit throws 3 harmless chunks (markers 2/3)");
  // a chunk flies under gravity, then bursts (marker 4's 32 frames) and ends
  if (!chunks.empty()) {
    uint32_t g = chunks[0]->guest;
    double vy0 = 0, vy1 = 0;
    for (int i = 0; i < 80; i++) {
      frame({});
      if (i == 0) vy0 = fake_s(g)->f[SF_VY];
      if (i == 5) vy1 = fake_s(g)->f[SF_VY];
    }
    CHECK(vy0 < -80 && vy1 > vy0 && std::fabs(vy1 - vy0 - 5 * 420 * kDt) < 1e-6, "chunk: flies up and out under 420 px/s^2");
    CHECK(fake_s(g)->ended, "chunk: bursts and ends within 0.6 + 0.53 s");
  }
  // its death: 60 ticks, an explosion every 6 (ticks 1, 7, ...) and a chunk every 6 (2, 8, ...), still; collision
  // off by the option
  g_s.clear();
  int n = dying(e);
  CHECK(n == 60, "worm: dying answers a 60-tick sequence");
  sequence(e, n, 0);
  auto boom = shots_of(W, 0x4050, 4);
  int ch = (int)shots_of(W, 0x4050, 2).size() + (int)shots_of(W, 0x4050, 3).size();
  CHECK(boom.size() == 10 && ch == 10, "worm: 10 explosions and 10 chunks in its 60 ticks");
  CHECK(e.mvx == 0 && e.mvy == 0, "worm: still while it dies");
  bool off = !boom.empty() && boom[0]->r.attributes == 0x40000000u && std::fabs(boom[0]->r.y - 900 - 18) <= 4 + 1e-9;
  CHECK(off, "worm: explosions harmless, 18 px below the hang point (+-4)");
}

// ---- the Skeleton Bomber
static void test_bomber(LoadedMod* m) {
  const uint32_t B = 0x40002000;
  FakeE& e = g_e[1];
  place(e, B, enemy_decl_of_id(m->mod.index, "sbomb"), 800, kFloor, 1250, kFloor, true);   // (the player far right)
  g_s.clear();
  frame({1});
  CHECK(std::fabs(e.mvx - 15) < 1e-9, "bomber: walks toward the player at 0.25 px/tick (15 px/s)");
  // the throw: in range, it stops, faces the player and throws at tick 21: 14 px ahead, 24 px up, fire
  e.f[EF_TARGET_X] = e.f[EF_X] + 100, e.f[EF_TARGET_Y] = kFloor - 40;
  int stop_frames = 0, thrown_at = -1;
  for (int i = 0; i < 60 * 4 && thrown_at < 0; i++) {
    double x_before = e.f[EF_X];
    frame({1});
    if (e.mvx == 0) stop_frames++;
    if (!shots_of(B, 0x4007).empty()) thrown_at = i, (void)x_before;
    e.f[EF_TARGET_X] = e.f[EF_X] + 100;
  }
  auto bombs = shots_of(B, 0x4007);
  CHECK(bombs.size() == 1 && stop_frames >= 21, "bomber: stops and throws one bomb");
  if (bombs.empty()) return;
  FakeS* b = bombs[0];
  CHECK(b->r.attributes == 0x4000010Au && b->r.power == 1 && std::fabs(b->r.y - (kFloor - 24)) < 1e-9,
        "bomber: the bomb (11, 0x4007), fire 0x4000010A, 24 px above the feet");
  CHECK(b->r.marker >= 1, "bomber: the bomb's marker names its row");
  // the bomb follows its row (puppet): it rises then falls, explodes on the floor, and ends 48 ticks later
  uint32_t g = b->guest;
  double top = 1e9;
  int frames = 0;
  bool rose = false;
  while (frames < 600 && !fake_s(g)->ended) {
    frame({1});
    FakeS* t = fake_s(g);
    if (t->f[SF_Y] < top) top = t->f[SF_Y];
    if (t->f[SF_VY] < 0) rose = true;
    frames++;
  }
  CHECK(rose && top < kFloor - 30, "bomb: thrown up and over (follows its row)");
  CHECK(fake_s(g)->ended && frames < 360, "bomb: ends after its blast (on the floor, before 6 s)");
  CHECK(std::fabs(fake_s(g)->f[SF_Y] - kFloor) < 12, "bomb: blew up at the floor");
  // a hit: absorbed, 12 ticks still
  bool absorb = false;
  hurt(e, &absorb);
  int still = 0;
  e.f[EF_TARGET_X] = 1290;   // (out of range: walking)
  for (int i = 0; i < 20; i++) {
    frame({1});
    still += e.mvx == 0;
  }
  CHECK(absorb && still >= 12 && still <= 13, "bomber: a hit is absorbed and stuns it 12 ticks");
  // walls turn it (the wall at 1300)
  e.f[EF_X] = 1270, e.f[EF_TARGET_X] = 1280;
  bool turned = false;
  for (int i = 0; i < 60 * 6; i++) {
    frame({1});
    if (e.mvx < 0) turned = true;
    e.f[EF_TARGET_X] = 5000;   // (far: no throws)
    e.f[EF_TARGET_Y] = kFloor - 500;
  }
  CHECK(turned && e.f[EF_X] < 1300, "bomber: turns at a wall");
  // its death: 32 ticks still, bombs in flight go with it on the last
  e.f[EF_TARGET_X] = e.f[EF_X] + 60, e.f[EF_TARGET_Y] = kFloor - 20;
  g_s.clear();
  for (int i = 0; i < 60 * 5 && shots_of(B, 0x4007).empty(); i++) frame({1});
  int n = dying(e);
  CHECK(n == 32, "bomber: dying answers a 32-tick sequence");
  sequence(e, n, 1);
  frame({});   // (the shots read the removal)
  bool all_end = !g_s.empty();
  for (auto& s : g_s) all_end = all_end && s.ended;
  CHECK(all_end && e.mvx == 0 && e.mvy == 0, "bomber: still while it dies; its bombs go with it");
}

// ---- Cerberus
static void test_cerberus(LoadedMod* m) {
  const uint32_t C = 0x40003000;
  FakeE& e = g_e[2];
  place(e, C, enemy_decl_of_id(m->mod.index, "cerbs"), kX0, kFloor - 120, kX0 + 400, kFloor, false);   // (placed high)
  g_s.clear();
  g_cues.clear();
  for (int i = 0; i < 60; i++) frame({2});
  CHECK(std::fabs(e.f[EF_Y] - kFloor) < 1, "cerberus: placed above the floor, he drops onto it");
  CHECK(std::fabs(e.f[EF_X] - kX0) < 1e-6, "cerberus: sleeps while the player is far");
  e.f[EF_TARGET_X] = kX0 + 120;   // (within 160 px: wakes)
  for (int i = 0; i < 40; i++) frame({2});
  bool walking = std::fabs(e.mvx) > 0 || std::fabs(e.f[EF_X] - kX0) > 0;
  for (int i = 0; i < 60 && !walking; i++) {
    frame({2});
    walking = std::fabs(e.f[EF_X] - kX0) > 0.4;
  }
  CHECK(walking, "cerberus: wakes within 160 px and walks 30 ticks later");
  // the fight: the player stays near; over 3 minutes he must howl, pick both other attacks, sweep the laser (25 hit
  // pieces, 0x4000000A) and call the orbs (lightning shots 0x4000040A, power 0.8), and stay inside his room
  int beam_hits = 0, lightning = 0, max_rows = 0;
  double min_x = 1e9, max_x = -1e9;
  for (int i = 0; i < 60 * 180; i++) {
    e.f[EF_TARGET_X] = e.f[EF_X] + ((i / 600) % 2 ? 90 : -90);
    frame({2});
    min_x = std::fmin(min_x, e.f[EF_X]), max_x = std::fmax(max_x, e.f[EF_X]);
    int live = 0;
    for (auto& s : g_s) live += !s.ended;
    max_rows = live > max_rows ? live : max_rows;
  }
  bool spell = true, followed = false;
  for (auto& s : g_s) {
    beam_hits += s.r.attributes == 0x4000000Au && s.r.power == 1;
    bool l = s.r.attributes == 0x4000040Au && std::fabs(s.r.power - 0.8) < 1e-9;
    lightning += l;
    if (l) spell = spell && s.r.category == 8 && s.r.id == 26 && s.decl == g_decl_orb;
    if (l && s.frames > 1 && (s.f[SF_X] != s.r.x || s.f[SF_Y] != s.r.y)) followed = true;
  }
  CHECK(spell, "cerberus: the orbs and bolts are Lightning Orb spell shots (8, 26), the cerbs-orb line's");
  CHECK(followed, "cerberus: his spell shots follow his rows (souls.lua: an enemy owner)");
  CHECK(count_cue("VX_EN_CERB_HOWL") >= 2 && count_cue("VX_EN_CERB_GROWL") >= 1 && count_cue("VX_EN_CERB_LEAP") >= 1 &&
            count_cue("VX_EN_CERB_LAND") >= 1,
        "cerberus: howls (the picker), growls, leaps and lands (his bank's cues)");
  CHECK(beam_hits >= 25 && count_cue("VX_EN_CERB_LASER") >= 1, "cerberus: the laser (its hum, 25 damaging pieces)");
  CHECK(lightning >= 2 && count_cue("VX_EN_CERB_FLARE") >= 1, "cerberus: the lightning orbs flare and rain bolts");
  CHECK(min_x >= kX0 - 190 - 1 && max_x <= kX0 + 190 + 1, "cerberus: stays within 190 px of his room's centre");
  CHECK(max_rows <= 64, "cerberus: at most 64 shots out at once");
  // his death: 450 ticks; the death howl once, his shots dropped at once, explosions, still
  g_cues.clear();
  int n = dying(e);
  CHECK(n == 450, "cerberus: dying answers a 450-tick sequence");
  size_t before = g_s.size();
  double x = e.f[EF_X], y = e.f[EF_Y];
  sequence(e, n, 2);
  int booms = 0;
  for (size_t i = before; i < g_s.size(); i++) booms += g_s[i].r.attributes == 0x40000000u;
  bool dropped = true;
  for (size_t i = 0; i < before; i++) dropped = dropped && g_s[i].ended;
  CHECK(count_cue("VX_EN_CERB_DEATH") == 1, "cerberus: the death howl once");
  CHECK(dropped, "cerberus: his shots are dropped when he dies");
  CHECK(booms == 2 * (419 / 4), "cerberus: 2 explosions every 4 ticks until tick 420");
  // (his first death frame drops the shake's +-1 px: the compiled one steers onto his CotM position too)
  CHECK(std::fabs(e.f[EF_X] - x) <= 1 + 1e-6 && std::fabs(e.f[EF_Y] - y) < 1e-6 && e.mvx == 0 && e.mvy == 0,
        "cerberus: stays put while he dies");
}

// ---- the souls and the Lightning Orb (part D2; a player's casts: no owner handle the engine knows)
static const uint32_t kPlayer = 0x40009000;
static void soul_frames(int n) {
  for (int i = 0; i < n; i++) frame({});
}
static void test_worm_soul() {
  g_s.clear();
  uint32_t g = add_soul(g_decl_wsoul, kPlayer, true, 1000, kFloor, 1, 2, 0, 116).guest;   // (level 2: 3.5 s / 9 s)
  frame({});
  FakeS* s = fake_s(g);
  CHECK(std::fabs(s->f[SF_X] - (1000 + 20 + 90 * kDt)) < 1e-6 && std::fabs(s->f[SF_Y] - (kFloor - 40 - 210 * kDt)) < 1e-6,
        "worm soul: thrown from the hand (20 ahead, 40 up) at 90 / 210 px/s");
  double top = 1e9;
  bool crawled = false;
  int handover = -1;
  for (int i = 0; i < 60 * 3 + 40; i++) {
    frame({});
    s = fake_s(g);
    top = std::fmin(top, s->f[SF_Y]);
    if (s->f[SF_STATE] == 2 && std::fabs(s->f[SF_VX] - 24) < 1e-9) crawled = true;
    if (handover < 0 && s->mode == 2) handover = i + 2;
  }
  CHECK(top < kFloor - 60 && crawled, "worm soul: arcs up, lands and crawls at 24 px/s (not the zombie's 60)");
  char msg[160];
  snprintf(msg, sizeof msg, "worm soul: before the template's 3.5 s limit the script takes over (instead), alive (%.3f s)",
           handover * kDt);
  CHECK(handover > 0 && handover * kDt < 3.5 && handover * kDt > 3.3 && !s->ended, msg);
  s->f[SF_X] = 1290;   // (crawling right into the wall at 1300)
  bool turned = false;
  int frames = 0;
  while (!fake_s(g)->ended && frames < 60 * 10) {
    frame({});
    frames++;
    if (fake_s(g)->f[SF_VX] < -23) turned = true;
  }
  double life = (frames + 3 * 60 + 42) * kDt;
  CHECK(turned, "worm soul: its own crawl turns at a wall");
  CHECK(fake_s(g)->ended && std::fabs(life - 9) < 0.1, "worm soul: ends at 8 + 0.5 x level s (9 s at level 2)");
}
static void test_orb(int decl, uint32_t kind, uint32_t sid, const char* what) {
  char msg[160];
  g_s.clear();
  g_spawns = 0;
  uint32_t g = add_soul(decl, kPlayer, true, 1000, kFloor, -1, 3, kind, sid).guest;   // (level 3: rains 120 ticks)
  frame({});
  FakeS* s = fake_s(g);
  snprintf(msg, sizeof msg, "%s: starts at the hand (16 ahead, 40 up) and rises 6 px a tick", what);
  CHECK(std::fabs(s->f[SF_X] - 984) < 1e-6 && std::fabs(s->f[SF_Y] - (kFloor - 40 - 6)) < 1e-6, msg);
  int frames = 1;
  while (!fake_s(g)->ended && frames < 600) {
    frame({});
    frames++;
  }
  // rise 112 px (19 ticks, the 19th moves 4), swell 5, rain 90 + 10 x level, fade 24 ticks; the last ends it
  snprintf(msg, sizeof msg, "%s: rises, swells, rains 1.5 s + level x 1/6 s and fades (%d frames)", what, frames);
  CHECK(fake_s(g)->ended && frames == 19 + 5 + 120 + 24, msg);
  soul_frames(20);   // (the last pieces)
  int pieces = 0, gen_ok = 1, ended = 1, below = 0;
  for (auto& p : g_s) {
    if (!p.spawned) continue;
    pieces++;
    gen_ok &= p.kind == kind && p.sid == sid && p.f[SF_LEVEL] == 3 && p.owner == kPlayer && p.f[SF_OWNER] == 0;
    ended &= p.ended && p.frames == 12;
    below += p.f[SF_Y] >= kFloor;
  }
  snprintf(msg, sizeof msg, "%s: bolt columns of the caster's own module (%u, %u), level and owner (%d pieces)", what,
           kind, sid, pieces);
  CHECK(pieces > 30 && gen_ok && g_spawns == pieces, msg);
  snprintf(msg, sizeof msg, "%s: each piece shows 12 ticks; the columns stop at the floor", what);
  CHECK(ended && below == 0, msg);
}
static void test_bomb_soul() {
  g_s.clear();
  uint32_t g = add_soul(g_decl_bsoul, kPlayer, true, 800, kFloor, -1, 0, 0, 118).guest;
  frame({});
  FakeS* s = fake_s(g);
  CHECK(s->keep && std::fabs(s->f[SF_X] - (784 - 3)) < 1e-6 && std::fabs(s->f[SF_Y] - (kFloor - 40 - 2.5)) < 1e-6,
        "bomb soul: lobbed from the hand (16 ahead, 40 up), 3 / 2.5 px a tick; its \"end now\" kept");
  int frames = 1, blast_at = -1;
  while (!fake_s(g)->ended && frames < 600) {
    frame({});
    frames++;
    s = fake_s(g);
    if (blast_at < 0 && s->f[SF_VX] == 0 && s->f[SF_VY] == 0) blast_at = frames;
  }
  CHECK(blast_at > 0 && std::fabs(fake_s(g)->f[SF_Y] - kFloor) < 8, "bomb soul: explodes at the floor");
  CHECK(fake_s(g)->ended && frames - blast_at == 48 && !fake_s(g)->keep, "bomb soul: the blast lasts 48 ticks, then ends");
  // a hit in flight (a new contact, or the template's "end now" swallowed): explodes at once
  for (int how = 0; how < 2; how++) {
    g_s.clear();
    g = add_soul(g_decl_bsoul, kPlayer, true, 800, kFloor - 200, 1, 0, 0, 118).guest;
    soul_frames(5);
    if (how == 0) fake_s(g)->f[SF_STRUCK] = 1234;
    else fake_s(g)->f[SF_ENDS] = 1;
    frame({});
    s = fake_s(g);
    CHECK(!s->ended && s->f[SF_VX] == 0 && s->f[SF_VY] == 0 && s->f[SF_Y] < kFloor - 200,
          how ? "bomb soul: a swallowed \"end now\" in flight explodes it there" : "bomb soul: a contact in flight explodes it there");
  }
}

int main(int argc, char** argv) {
  setvbuf(stdout, nullptr, _IONBF, 0);
  if (argc < 2) {
    printf("usage: engine_test.exe <folder with behaviour\\cotm-enemies>\n");
    return 2;
  }
  thread_init();
  clock_calibrate();
  handles_init(g_handles, 1u << 16);
  g_game = {};
  g_game.call = &mock_call;
  g_game.sound = &mock_sound;
  g_game.enemy_decl = &mock_enemy_decl;
  g_game.enemy_field = &mock_enemy_field;
  g_game.enemy_op = &mock_enemy_op;
  g_game.enemy_shot = &mock_enemy_shot;
  g_game.shot_decl = &mock_shot_decl;
  g_game.shot_field = &mock_shot_field;
  g_game.shot_op = &mock_shot_op;
  g_game.spawn_shot = &mock_spawn_shot;
  SetEnvironmentVariableA("HOD_BEHAVIOUR", "cotm-enemies");
  SetEnvironmentVariableA("HOD_FEATURE_DATA", argv[1]);
  CHECK(load_mods(1, sink) == 1, "load: the Mod Loader's folder loads (five scripts, three enemies, seven shots)");
  LoadedMod* m = find("cotm-enemies");
  if (!m || m->mod.off.load() || !m->lua) {
    printf("--- log\n%s---\n", g_log.c_str());
    return 1;
  }
  CHECK(g_nenemy_decls == 10, "load: ten declarations");
  g_decl_small = enemy_decl_of_id(m->mod.index, "pworm-small", true);
  g_decl_bomb = enemy_decl_of_id(m->mod.index, "sbomb-bomb", true);
  g_decl_cshot = enemy_decl_of_id(m->mod.index, "cerbs-shot", true);
  g_decl_wsoul = enemy_decl_of_id(m->mod.index, "pworm-soul", true);
  g_decl_csoul = enemy_decl_of_id(m->mod.index, "cerbs-soul", true);
  g_decl_orb = enemy_decl_of_id(m->mod.index, "cerbs-orb", true);
  g_decl_bsoul = enemy_decl_of_id(m->mod.index, "sbomb-soul", true);
  CHECK(g_decl_wsoul >= 0 && g_decl_csoul >= 0 && g_decl_orb >= 0 && g_decl_bsoul >= 0 &&
            !g_enemy_decls[g_decl_wsoul].instead && g_enemy_decls[g_decl_orb].instead &&
            g_enemy_decls[g_decl_bsoul].instead && !strcmp(bhtmpl::kTemplates[g_enemy_decls[g_decl_orb].o.tmpl].name, "zombie_soul"),
        "load: the souls' and the Orb's shot lines (template zombie_soul; the worm soul beside)");
  CHECK(g_decl_small >= 0 && g_decl_bomb >= 0 && g_decl_cshot >= 0 && !g_enemy_decls[g_decl_small].instead &&
            g_enemy_decls[g_decl_bomb].instead,
        "load: the shot lines (small worms beside, the puppets instead)");
  {
    GameScope scope(&g_ctx_tag, g_fake_base);
    ev_stage_start();
  }
  test_worm(m);
  test_bomber(m);
  test_cerberus(m);
  test_worm_soul();
  test_orb(g_decl_orb, 8, 26, "orb");
  test_orb(g_decl_csoul, 0, 117, "cerberus soul");
  test_bomb_soul();
  CHECK(!m->mod.off.load() && !has("error") && !has("budget"), "no script error, no budget stop, the mod still on");
  if (g_fail) printf("--- log\n%s---\n", g_log.c_str());
  printf("%d passed, %d failed\n", g_ok, g_fail);
  return g_fail ? 1 : 0;
}
