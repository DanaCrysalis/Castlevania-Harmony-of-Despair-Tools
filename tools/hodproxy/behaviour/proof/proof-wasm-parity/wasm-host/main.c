// proof-wasm-parity / wasm-host: the in-game check of the WASM host-character calls and events (Lua/WASM parity,
// 2026-12-03, stages 2 and 4), a WASM twin of proof-nathan-host/smoke: it hosts seat 13 (Simon's template) as the
// character "whost" and logs "wasm-host: ..." lines. Every 4 s while the local host stands on the ground it pushes it
// right for one update (velocity.x 120, about 2 px), and it turns the weapon_y group off for 2 s after the spawn.
// README.md next to this folder lists the lines to look for. Build: ..\build.cmd
#define IMP(n) __attribute__((import_module("hod"), import_name(n)))
#define EXP(n) __attribute__((export_name(n)))
IMP("on") int hod_on(const char* name, int len, int fn, int order);
IMP("log") void hod_log(int level, const char* p, int len);
IMP("get_num") double hod_get_num(int h, const char* name, int len);
IMP("set") int hod_set(int p, const char* name, int len, double v);
IMP("character") int hod_character(int p, char* dst, int cap);
IMP("grounded") int hod_grounded(int p);
IMP("native_off") int hod_native_off(int p, const char* group, int len, int off);
IMP("motion_map") int hod_motion_map(int p, const int* ents, int n);
IMP("mute_native_voice") int hod_mute_native_voice(int p, int on);

static char g_line[200];
static int g_n;
static void l_begin(const char* s) {
  g_n = 0;
  const char* pre = "wasm-host: ";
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

static int g_host, g_frames, g_pushes, n_enter, n_exit, n_land, g_off_on;
static char g_name[16];

static void cspawn(int p) {
  int len = hod_character(p, g_name, (int)sizeof g_name - 1);
  if (len > 0 && len < (int)sizeof g_name) g_name[len] = 0;
  int local = hod_get_num(p, "is_local", 8) == 1;
  if (local) g_host = p, g_frames = 0;
  l_begin("spawn character=");
  l_str(len > 0 ? g_name : "nil");
  l_str(" local=");
  l_int(local);
  l_str(" grounded=");
  l_int(hod_grounded(p));
  l_str(" walk_x100=");
  l_int((long long)(hod_get_num(p, "move.walk_speed", 15) * 100));
  l_end();
  if (!local) return;
  g_off_on = hod_native_off(p, "weapon_y", 8, 1);
  l_begin("native_off weapon_y 1 -> ");
  l_int(g_off_on);
  l_str(" motion_map clear -> ");
  l_int(hod_motion_map(p, 0, 0));
  l_str(" mute_native_voice 0 -> ");
  l_int(hod_mute_native_voice(p, 0));
  l_end();
}
static void before(int p, double dt) {
  (void)dt;
  if (!g_host || p != g_host) return;
  g_frames++;
  if (g_frames == 120 && g_off_on == 1) {
    l_begin("native_off weapon_y 0 -> ");
    l_int(hod_native_off(p, "weapon_y", 8, 0));
    l_end();
  }
  if (g_frames % 240 == 0 && hod_grounded(p) == 1) {
    int r = hod_set(p, "velocity.x", 10, 120);
    if (g_pushes++ < 3) {
      l_begin("set velocity.x 120 -> ");
      l_int(r);
      l_str(" read back=");
      l_int((long long)hod_get_num(p, "velocity.x", 10));
      l_end();
    }
  }
}
static void senter(int p, int s) {
  if (p == g_host && n_enter++ < 6) {
    l_begin("state_enter ");
    l_int(s);
    l_end();
  }
}
static void sexit(int p, int s) {
  if (p == g_host && n_exit++ < 6) {
    l_begin("state_exit ");
    l_int(s);
    l_end();
  }
}
static void land(int p) {
  if (p == g_host && n_land++ < 3) {
    l_begin("land");
    l_end();
  }
}

EXP("hod_init") void hod_init(void) {
  int ok = hod_on("character_spawn", 15, (int)cspawn, 0) & hod_on("before_update", 13, (int)before, 0) &
           hod_on("state_enter", 11, (int)senter, 0) & hod_on("state_exit", 10, (int)sexit, 0) &
           hod_on("land", 4, (int)land, 0);
  l_begin("loaded, handlers registered=");
  l_int(ok);
  l_end();
}
