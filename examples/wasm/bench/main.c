// Example: a benchmark module, the WASM variant of a Lua/WASM speed test (the HoD Map Editor's proof "proof-bench").
// It does the same fixed work every frame in five timed windows, so you can compare how fast the engine runs it on
// wasm3 (the interpreter) and as native code (the Mod Loader's compile at Start, when wamrc is available).
// Each window logs "bench-wasm: BEGIN <name> frame=N" and "bench-wasm: END <name> frame=N sum=<checksum>"; the log's
// own time stamps give the time (a script has no clock). The windows: math (integer and float loops), array (fill,
// sort, sum), calls (2,000 hod.get_num reads), div (integer and float divides), all (math + array + calls).
// The numbers to run come from settings.json (the data file "settings"); see README.md in this folder's parent.
// Build: clang --target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin -Wl,--no-entry -Wl,--allow-undefined
//        -Wl,--initial-memory=131072 -Wl,--max-memory=16777216 main.c -o main.wasm   (build.cmd here does it and
//        packs bench-wasm.hodmod)
#define IMP(n) __attribute__((import_module("hod"), import_name(n)))
#define EXP(n) __attribute__((export_name(n)))
typedef unsigned int u32;
typedef unsigned long long u64;

IMP("on") int hod_on(const char* name, int len, int fn, int order);
IMP("log") void hod_log(int level, const char* p, int len);
IMP("data_num") double hod_data_num(const char* name, int nl, const char* path, int pl);
IMP("get_num") double hod_get_num(int p, const char* name, int len);
IMP("players") int hod_players(int* dst, int max);

static int slen(const char* s) { int n = 0; while (s[n]) n++; return n; }
static double setting(const char* path) { return hod_data_num("settings", 8, path, slen(path)); }
static double floor_(double v) { return __builtin_floor(v); }

static int g_nd, g_reps, g_lead, g_gap, g_win, g_ni, g_nf, g_na, g_ns, g_nc, g_only;
static int g_player;
#define MAXA 4096
static int g_arr[MAXA];

static u32 work_math(void) {
  u32 x = 12345, acc = 0;
  for (int i = 0; i < g_ni; i++) {
    x = x * 1664525u + 1013904223u;
    acc = (acc ^ (x >> 7)) + (x & 255u);
  }
  double y = 1.0, f = 0.0;
  for (int i = 0; i < g_nf; i++) {
    y = y * 0.999 + 0.5 * (1.0 - i * 0.0001);
    f = f + y * 0.25;
  }
  return acc + (u32)(long long)floor_(f * 1000.0);
}

static u32 work_array(void) {
  for (int i = 0; i < g_na; i++) g_arr[i] = (i * 7919 + 13) & 1023;
  for (int i = 1; i < g_ns; i++) {
    int v = g_arr[i], j = i - 1;
    while (j >= 0 && g_arr[j] > v) { g_arr[j + 1] = g_arr[j]; j--; }
    g_arr[j + 1] = v;
  }
  u32 s = 0;
  for (int i = 0; i < g_na; i++) s = s + (u32)g_arr[i] * (u32)((i & 7) + 1);
  return s;
}

static u32 work_calls(void) {
  double s = 0.0;
  for (int k = 0; k < g_nc / 4; k++)
    s = s + hod_get_num(g_player, "hp", 2) + hod_get_num(g_player, "x", 1) + hod_get_num(g_player, "y", 1) +
        hod_get_num(g_player, "mp", 2);
  return (u32)(long long)floor_(s);
}

static u32 work_div(void) {   // the divisions the other windows avoid (36,000 gas units = 720 ops each)
  u32 acc = 0;
  double f = 0.0;
  for (int i = 0; i < g_nd; i++) {
    acc = acc + (u32)((i * 7919 + 13) % 1009);
    f = f + 1.0 / (1.0 + i);
  }
  return acc + (u32)(long long)floor_(f * 1000.0);
}

static u32 work(int w) {   // 0 math, 1 array, 2 calls, 3 div, 4 all
  switch (w) {
    case 0: return work_math();
    case 1: return work_array();
    case 2: return work_calls();
    case 3: return work_div();
    default: return work_math() + work_array() + work_calls();
  }
}

static char* put_str(char* o, const char* s) { while (*s) *o++ = *s++; return o; }
static char* put_int(char* o, long long v) {
  char t[24];
  int n = 0;
  if (v < 0) *o++ = '-', v = -v;
  do t[n++] = (char)('0' + v % 10), v /= 10; while (v);
  while (n) *o++ = t[--n];
  return o;
}
static void say(const char* a, const char* name, const char* b, long long n1, const char* c, long long n2, int use2) {
  char buf[200], *o = buf;
  o = put_str(o, a);
  o = put_str(o, name);
  o = put_str(o, b);
  o = put_int(o, n1);
  if (use2) o = put_str(o, c), o = put_int(o, n2);
  hod_log(1, buf, (int)(o - buf));
}

static const char* const kNames[5] = {"math", "array", "calls", "div", "all"};
static int g_nplan, g_from[5], g_to[5], g_w[5];
static int g_frame, g_done;
static u32 g_sum;

static int g_active = -1;   // the window's work (0 math, 1 array, 2 calls, 3 div, 4 all) or -1

// handler 1 keeps the schedule and logs; every handler runs the active window's work once
static void frame_k(int k) {
  if (!g_player) {
    int h[4];
    if (hod_players(h, 4) < 1) return;
    g_player = h[0];
  }
  if (k == 1) {
    g_frame++;
    g_active = -1;
    if (g_frame == 1) {
      char buf[260], *o = buf;
      o = put_str(o, "bench-wasm: START lead="); o = put_int(o, g_lead);
      o = put_str(o, " gap="); o = put_int(o, g_gap);
      o = put_str(o, " window="); o = put_int(o, g_win);
      o = put_str(o, " reps="); o = put_int(o, g_reps);
      o = put_str(o, " ints="); o = put_int(o, g_ni);
      o = put_str(o, " floats="); o = put_int(o, g_nf);
      o = put_str(o, " array="); o = put_int(o, g_na);
      o = put_str(o, " sort="); o = put_int(o, g_ns);
      o = put_str(o, " calls="); o = put_int(o, g_nc);
      o = put_str(o, " div="); o = put_int(o, g_nd);
      hod_log(1, buf, (int)(o - buf));
    }
    for (int w = 0; w < g_nplan; w++) {
      if (g_frame >= g_from[w] && g_frame < g_to[w]) {
        if (g_frame == g_from[w]) say("bench-wasm: BEGIN ", kNames[g_w[w]], " frame=", g_frame, "", 0, 0);
        g_active = g_w[w];
      } else if (g_frame == g_to[w]) {
        say("bench-wasm: END ", kNames[g_w[w]], " frame=", g_frame, " sum=", g_sum, 1);
      }
    }
    if (g_frame == g_done) say("bench-wasm: DONE", "", " frame=", g_frame, "", 0, 0);
  }
  if (g_active >= 0) g_sum = work(g_active);
}
static void on_frame1(int p, double dt) { (void)p; (void)dt; frame_k(1); }
static void on_frame2(int p, double dt) { (void)p; (void)dt; frame_k(2); }
static void on_frame3(int p, double dt) { (void)p; (void)dt; frame_k(3); }
static void on_frame4(int p, double dt) { (void)p; (void)dt; frame_k(4); }

EXP("hod_init") void hod_init(void) {
  g_lead = (int)setting("/lead_frames"), g_gap = (int)setting("/gap_frames"), g_win = (int)setting("/window_frames");
  g_ni = (int)setting("/int_iters"), g_nf = (int)setting("/float_iters"), g_na = (int)setting("/array_n");
  g_ns = (int)setting("/sort_n"), g_nc = (int)setting("/calls"), g_only = (int)setting("/only"), g_reps = (int)setting("/reps"), g_nd = (int)setting("/div_iters");
  if (g_win < 1 || g_lead < 0 || g_gap < 0 || g_ni < 0 || g_nf < 0 || g_na < 1 || g_na > MAXA || g_ns < 1 || g_ns > g_na ||
      g_nc < 4 || g_reps < 1 || g_reps > 4 || g_nd < 0 || g_only < 0 || g_only > 4) {
    hod_log(3, "bench-wasm: settings refused", 27);
    return;
  }
  int t = g_lead;
  for (int w = 0; w < 5; w++) {   // (only = 0: math, array, calls, div, then math+array+calls in one frame; else just that one)
    if (g_only && w != g_only - 1) continue;
    g_from[g_nplan] = t, g_to[g_nplan] = t + g_win, g_w[g_nplan++] = w;
    t += g_win + g_gap;
  }
  g_done = t;
  void (*const fns[4])(int, double) = {on_frame1, on_frame2, on_frame3, on_frame4};
  for (int k = 0; k < g_reps; k++) hod_on("frame", 5, (int)(unsigned long)fns[k], 0);
}
