// proof-wasm-parity / wasm-enemy: the in-game check of a WASM mod's own enemy and shot (parity stage 3, 2026-12-03).
// The mod is tools/make_test_wasm_enemy_mod.py's "zz-wasm-enemy": a Bat clone (enemy "wbat", think instead) and a
// RegionHuman shot clone (shot "wball", legion_body, think beside). The script holds the bat near where it appeared
// (a slow sway, so a runner can hit it without chasing), fires one shot every 3 s, and ends each shot after 4 s.
// Every piece logs a few "wasm-enemy: ..." lines to hodproxy.log; README.md next to this folder lists them.
// Build: ..\build.cmd (clang --target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin ...)
#define IMP(n) __attribute__((import_module("hod"), import_name(n)))
#define EXP(n) __attribute__((export_name(n)))
IMP("on") int hod_on(const char* name, int len, int fn, int order);
IMP("log") void hod_log(int level, const char* p, int len);
IMP("kind") int hod_kind(int h);
IMP("get_num") double hod_get_num(int h, const char* name, int len);
IMP("decl_id") int hod_decl_id(int h, char* dst, int cap);
IMP("enemy_move") int hod_enemy_move(int e, double vx, double vy);
IMP("enemy_shot") int hod_enemy_shot(int e, int id, int category, double x, double y, double power, int attributes,
                                     int marker);
IMP("shot_end") int hod_shot_end(int s, int die);
IMP("shot_owner") int hod_shot_owner(int s);

#define SHOT_ID 0x4052        // (dllshotZzWasm's shot id: make_test_wasm_enemy_mod.py, its preload line)
#define SHOT_CATEGORY 11
#define SHOT_ATTRIBUTES 0x40000042   // (Legion's body request, as the CotM worm's harmful one without the poison)
#define FIRE_EVERY 180        // think frames (3 s at 60)
#define SHOT_LIFE 240         // shot_think frames (4 s)
#define SWAY_FRAMES 90        // the sway turns every 1.5 s
#define SWAY_SPEED 40.0       // px/s
#define MAX_EN 8
#define MAX_SH 32

static int slen(const char* s) {
  int n = 0;
  while (s[n]) n++;
  return n;
}
// A log line: "wasm-enemy: " + parts (strings and integers)
static char g_line[200];
static int g_n;
static void l_begin(const char* s) {
  g_n = 0;
  const char* pre = "wasm-enemy: ";
  for (int i = 0; pre[i]; i++) g_line[g_n++] = pre[i];
  for (int i = 0; s[i] && g_n < 190; i++) g_line[g_n++] = s[i];
}
static void l_str(const char* s) {
  for (int i = 0; s[i] && g_n < 190; i++) g_line[g_n++] = s[i];
}
static void l_int(long long v) {
  char t[24];
  int k = 0;
  int neg = v < 0;
  unsigned long long u = neg ? (unsigned long long)(-v) : (unsigned long long)v;
  do {
    t[k++] = (char)('0' + u % 10);
    u /= 10;
  } while (u && k < 22);
  if (neg && g_n < 190) g_line[g_n++] = '-';
  while (k && g_n < 190) g_line[g_n++] = t[--k];
}
static void l_end(void) { hod_log(1, g_line, g_n); }
static int ok_num(double v) { return v == v && v > -1e7 && v < 1e7; }   // (not NaN, in range for an int)
static double num(int h, const char* name) { return hod_get_num(h, name, slen(name)); }

// Per-enemy state, by handle (a handle is never reused while its object lives; a dead one's row is taken again)
typedef struct {
  int h, frames;
  double home_x, home_y;
} Enemy;
static Enemy g_en[MAX_EN];
typedef struct {
  int h, frames;
} Shot;
static Shot g_sh[MAX_SH];

static int n_think, n_moved, n_fired, n_refused, n_dying, n_shot_think, n_owned, n_ended, n_other_decl,
    n_shot_logged;

static Enemy* enemy_row(int e) {
  Enemy* free_row = 0;
  for (int i = 0; i < MAX_EN; i++) {
    if (g_en[i].h == e) return &g_en[i];
    if (!free_row && (!g_en[i].h || hod_kind(g_en[i].h) != 2)) free_row = &g_en[i];
  }
  if (free_row) {
    free_row->h = e;
    free_row->frames = 0;
    free_row->home_x = num(e, "x");
    free_row->home_y = num(e, "y");
  }
  return free_row;
}
static Shot* shot_row(int s) {
  Shot* free_row = 0;
  for (int i = 0; i < MAX_SH; i++) {
    if (g_sh[i].h == s) return &g_sh[i];
    if (!free_row && (!g_sh[i].h || hod_kind(g_sh[i].h) != 4)) free_row = &g_sh[i];
  }
  if (free_row) {
    free_row->h = s;
    free_row->frames = 0;
  }
  return free_row;
}

static void think(int e, double dt) {
  (void)dt;
  char id[16];
  int len = hod_decl_id(e, id, sizeof id);
  if (len != 4 || id[0] != 'w' || id[1] != 'b') {   // (WASM think reaches every declaration of the mod: only "wbat")
    n_other_decl++;
    return;
  }
  n_think++;
  Enemy* r = enemy_row(e);
  if (!r) return;
  double x = num(e, "x"), y = num(e, "y");
  if (!ok_num(r->home_x) || !ok_num(r->home_y)) r->home_x = x, r->home_y = y;
  if (r->frames == 0 && n_think <= 3) {
    l_begin("think decl_id=");
    for (int i = 0; i < len && g_n < 190; i++) g_line[g_n++] = id[i];
    l_str(" kind=");
    l_int(hod_kind(e));
    if (ok_num(x) && ok_num(y)) {
      l_str(" x=");
      l_int((long long)x);
      l_str(" y=");
      l_int((long long)y);
    }
    double hp = num(e, "hp");
    if (ok_num(hp)) {
      l_str(" hp=");
      l_int((long long)hp);
    }
    l_end();
  }
  r->frames++;
  // hold it near home: a slow sway left and right, pulled back to home's height
  double vx = ((r->frames / SWAY_FRAMES) & 1) ? -SWAY_SPEED : SWAY_SPEED;
  double vy = 0;
  if (ok_num(x) && ok_num(r->home_x)) {
    double off = x - r->home_x;
    if (off > 60) vx = -SWAY_SPEED;
    if (off < -60) vx = SWAY_SPEED;
  }
  if (ok_num(y) && ok_num(r->home_y)) {
    vy = (r->home_y - y) * 3;
    if (vy > 120) vy = 120;
    if (vy < -120) vy = -120;
  }
  int moved = hod_enemy_move(e, vx, vy);
  n_moved += moved == 1;
  if (r->frames == 2 && n_think <= 6) {
    l_begin("enemy_move ");
    l_int((long long)vx);
    l_str(",");
    l_int((long long)vy);
    l_str(" -> ");
    l_int(moved);
    l_end();
  }
  if (r->frames % FIRE_EVERY == 0) {
    double nan = __builtin_nan("");
    int shot = hod_enemy_shot(e, SHOT_ID, SHOT_CATEGORY, nan, nan, 0.6, SHOT_ATTRIBUTES, 0);
    if (shot == 1) n_fired++; else n_refused++;
    if (n_fired + n_refused <= 4) {
      l_begin("enemy_shot id=");
      l_int(SHOT_ID);
      l_str(" -> ");
      l_int(shot);
      l_str(" fired=");
      l_int(n_fired);
      l_str(" refused=");
      l_int(n_refused);
      l_end();
    }
  }
}

static int dying(int e) {
  char id[16];
  int len = hod_decl_id(e, id, sizeof id);
  n_dying++;
  if (n_dying <= 3) {
    l_begin("dying decl_id=");
    for (int i = 0; i < len && i < 16 && g_n < 190; i++) g_line[g_n++] = id[i];
    l_str(" kind=");
    l_int(hod_kind(e));
    l_str(" answer=-1 (the template's own death)");
    l_end();
  }
  for (int i = 0; i < MAX_EN; i++)
    if (g_en[i].h == e) g_en[i].h = 0;
  return -1;
}

static void shot_think(int s, double dt) {
  (void)dt;
  n_shot_think++;
  Shot* r = shot_row(s);
  if (!r) return;
  r->frames++;
  if (r->frames == 1) {
    int owner = hod_shot_owner(s);
    int own_kind = owner ? hod_kind(owner) : 0;
    n_owned += own_kind == 2;
    if (++n_shot_logged <= 3) {
      char id[16];
      int len = hod_decl_id(s, id, sizeof id);
      l_begin("shot_think decl_id=");
      for (int i = 0; i < len && i < 16 && g_n < 190; i++) g_line[g_n++] = id[i];
      l_str(" kind=");
      l_int(hod_kind(s));
      l_str(" owner_kind=");
      l_int(own_kind);
      l_str(" owned=");
      l_int(n_owned);
      l_end();
    }
  }
  if (r->frames == SHOT_LIFE) {
    int ended = hod_shot_end(s, 0);
    n_ended += ended == 1;
    if (n_ended <= 3) {
      l_begin("shot_end after 4 s -> ");
      l_int(ended);
      l_str(" ended=");
      l_int(n_ended);
      l_end();
    }
    r->frames = -1000000;   // (the end takes effect at its next update, which may still think: keep the row, quiet;
                            // the kind check frees it once the shot is gone)
  }
}

EXP("hod_init") void hod_init(void) {
  int a = hod_on("think", 5, (int)think, 0);
  int b = hod_on("dying", 5, (int)dying, 0);
  int c = hod_on("shot_think", 10, (int)shot_think, 0);
  l_begin("loaded, handlers registered=");
  l_int(a == 1 && b == 1 && c == 1);
  l_end();
}
// (the offline load test reads these)
EXP("g_think") int g1(void) { return n_think; }
EXP("g_moved") int g2(void) { return n_moved; }
EXP("g_fired") int g3(void) { return n_fired; }
EXP("g_refused") int g4(void) { return n_refused; }
EXP("g_dying") int g5(void) { return n_dying; }
EXP("g_shot_think") int g6(void) { return n_shot_think; }
EXP("g_owned") int g7(void) { return n_owned; }
EXP("g_ended") int g8(void) { return n_ended; }
EXP("g_other") int g9(void) { return n_other_decl; }
