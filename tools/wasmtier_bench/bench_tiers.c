// WASM_LOADTIME_COMPILE.md B1 (offline): one proof-bench module run on the engine's patched wasm3 and on WAMR's AOT
// runtime, with the same hod.* stubs, the module's own frame schedule (lead, five windows, gaps) and per-frame
// timing. Dev only: no game, no engine handler path (the engine's own offline numbers are proof-bench/offline).
//
//   bench_tiers <file> <tier> [key=value ...]
//     file  a .wasm (tiers wasm3, wasm3gas) or an .aot made by wamrc from the same .wasm (tier aot)
//     tier  wasm3     the engine's wasm3, gas not armed (no metering code compiled)
//           wasm3gas  the engine's wasm3 with its gas metering armed (as the engine runs every handler)
//           aot       WAMR AOT (the plan's C2 configuration; the module's own gas, if any, is in its code)
//     key=value overrides a settings.json value (window_frames, int_iters, ...); "runs=N" repeats the whole schedule
//     and keeps each window's best median.
// Prints per window: median frame time (us), idle-subtracted net, and the checksum the module logged.
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "wasm3.h"
#include "wasm_export.h"

// ------------------------------------------------------------------------------------------------ the settings
static const char* kKeys[] = {"lead_frames", "gap_frames", "window_frames", "reps", "int_iters", "float_iters",
                              "array_n", "sort_n", "calls", "div_iters", "only"};
static double g_set[11] = {180, 120, 300, 1, 6000, 4000, 1500, 64, 2000, 200, 0};
static double setting(const char* path, int len) {   // path "/name"
  for (int k = 0; k < 11; k++)
    if ((int)strlen(kKeys[k]) == len - 1 && !strncmp(path + 1, kKeys[k], len - 1)) return g_set[k];
  return 0;
}

// ------------------------------------------------------------------------------------------------ the stubs' shared state
static int g_handler = -1;          // the frame handler's table index (hod.on)
static char g_sums[5][32];          // the checksum each window's END line gave
static const char* kWin[5] = {"math", "array", "calls", "div", "all"};

static void on_log(const char* p, int len) {   // "bench-wasm: END <name> frame=N sum=<s>"
  char b[256];
  if (len > 255) len = 255;
  memcpy(b, p, len), b[len] = 0;
  char* e = strstr(b, "END ");
  char* s = strstr(b, "sum=");
  if (!e || !s) return;
  for (int w = 0; w < 5; w++) {
    size_t n = strlen(kWin[w]);
    if (!strncmp(e + 4, kWin[w], n) && e[4 + n] == ' ') {
      snprintf(g_sums[w], sizeof g_sums[w], "%s", s + 4);
      return;
    }
  }
}
static double get_num(const char* name, int len) {
  if (len == 2 && !strncmp(name, "hp", 2)) return 100;
  if (len == 1 && name[0] == 'x') return 50;
  if (len == 1 && name[0] == 'y') return 30;
  if (len == 2 && !strncmp(name, "mp", 2)) return 40;
  return 0;
}

// ------------------------------------------------------------------------------------------------ wasm3
static m3ApiRawFunction(w3_on) {
  m3ApiReturnType(int32_t);
  m3ApiGetArg(int32_t, name); m3ApiGetArg(int32_t, len); m3ApiGetArg(int32_t, fn); m3ApiGetArg(int32_t, order);
  (void)name, (void)len, (void)order;
  g_handler = fn;
  m3ApiReturn(1);
}
static m3ApiRawFunction(w3_log) {
  m3ApiGetArg(int32_t, level); m3ApiGetArgMem(const char*, p); m3ApiGetArg(int32_t, len);
  (void)level;
  on_log(p, len);
  m3ApiSuccess();
}
static m3ApiRawFunction(w3_data_num) {
  m3ApiReturnType(double);
  m3ApiGetArgMem(const char*, name); m3ApiGetArg(int32_t, nl); m3ApiGetArgMem(const char*, path); m3ApiGetArg(int32_t, pl);
  (void)name, (void)nl;
  m3ApiReturn(setting(path, pl));
}
static m3ApiRawFunction(w3_get_num) {
  m3ApiReturnType(double);
  m3ApiGetArg(int32_t, p); m3ApiGetArgMem(const char*, name); m3ApiGetArg(int32_t, len);
  (void)p;
  m3ApiReturn(get_num(name, len));
}
static m3ApiRawFunction(w3_players) {
  m3ApiReturnType(int32_t);
  m3ApiGetArgMem(int32_t*, dst); m3ApiGetArg(int32_t, max);
  if (max >= 1) dst[0] = 1;
  m3ApiReturn(1);
}

typedef struct { IM3Runtime rt; IM3Module mod; IM3Function handler; int gas; } W3;
static const uint64_t kGas = 0x7FFFFFFFFFFFull;   // armed, never spent here

static int w3_open(W3* w, uint8_t* bytes, size_t n, int gas) {
  IM3Environment env = m3_NewEnvironment();
  w->rt = m3_NewRuntime(env, 256 * 1024, NULL);
  w->gas = gas;
  M3Result r = NULL;
  if (gas) r = m3_SetResourceLimit(w->rt, c_m3Limit_GasUnits, kGas);   // (armed before the load: metered code)
  if (!r) r = m3_ParseModule(env, &w->mod, bytes, (uint32_t)n);
  if (!r) r = m3_LoadModule(w->rt, w->mod);
  const char* sig[5][3] = {{"on", "i(iiii)", (const char*)w3_on}, {"log", "v(iii)", (const char*)w3_log},
                           {"data_num", "F(iiii)", (const char*)w3_data_num}, {"get_num", "F(iii)", (const char*)w3_get_num},
                           {"players", "i(ii)", (const char*)w3_players}};
  for (int k = 0; k < 5 && !r; k++) {
    r = m3_LinkRawFunction(w->mod, "hod", sig[k][0], sig[k][1], (M3RawCall)(void*)sig[k][2]);
    if (r == m3Err_functionLookupFailed) r = NULL;   // (an import the module doesn't use)
  }
  IM3Function init = NULL;
  if (!r) r = m3_FindFunction(&init, w->rt, "hod_init");
  if (!r && gas) r = m3_SetResourceLimit(w->rt, c_m3Limit_GasUnits, kGas);
  if (!r) r = m3_CallV(init);
  if (!r && g_handler >= 0) r = m3_GetTableFunction(&w->handler, w->mod, (uint32_t)g_handler);
  if (r) { fprintf(stderr, "wasm3: %s\n", r); return 0; }
  return w->handler != NULL;
}
static int w3_frame(W3* w) {
  int32_t p = 1;
  double dt = 1.0 / 60.0;
  const void* argv[2] = {&p, &dt};
  if (w->gas) m3_SetResourceLimit(w->rt, c_m3Limit_GasUnits, kGas);
  M3Result r = m3_Call(w->handler, 2, argv);
  if (r) { fprintf(stderr, "wasm3 frame: %s\n", r); return 0; }
  return 1;
}

// ------------------------------------------------------------------------------------------------ WAMR AOT
static void* app(wasm_exec_env_t e, int32_t off) {
  return wasm_runtime_addr_app_to_native(wasm_runtime_get_module_inst(e), (uint64_t)(uint32_t)off);
}
static int32_t a_on(wasm_exec_env_t e, int32_t name, int32_t len, int32_t fn, int32_t order) {
  (void)e, (void)name, (void)len, (void)order;
  g_handler = fn;
  return 1;
}
static void a_log(wasm_exec_env_t e, int32_t level, int32_t p, int32_t len) {
  (void)level;
  const char* s = (const char*)app(e, p);
  if (s && wasm_runtime_validate_app_addr(wasm_runtime_get_module_inst(e), (uint64_t)(uint32_t)p, (uint64_t)len))
    on_log(s, len);
}
static double a_data_num(wasm_exec_env_t e, int32_t name, int32_t nl, int32_t path, int32_t pl) {
  (void)name, (void)nl;
  return setting((const char*)app(e, path), pl);
}
static double a_get_num(wasm_exec_env_t e, int32_t p, int32_t name, int32_t len) {
  (void)p;
  return get_num((const char*)app(e, name), len);
}
static int32_t a_players(wasm_exec_env_t e, int32_t dst, int32_t max) {
  int32_t* d = (int32_t*)app(e, dst);
  if (max >= 1 && d) d[0] = 1;
  return 1;
}
static NativeSymbol kNatives[] = {
    {"on", (void*)a_on, "(iiii)i", NULL},
    {"log", (void*)a_log, "(iii)", NULL},
    {"data_num", (void*)a_data_num, "(iiii)F", NULL},
    {"get_num", (void*)a_get_num, "(iii)F", NULL},
    {"players", (void*)a_players, "(ii)i", NULL},
};

typedef struct { wasm_module_inst_t inst; wasm_exec_env_t env; } Aot;
static int aot_open(Aot* a, uint8_t* bytes, size_t n) {
  RuntimeInitArgs args;
  memset(&args, 0, sizeof args);
  args.mem_alloc_type = Alloc_With_System_Allocator;
  args.native_module_name = "hod";
  args.native_symbols = kNatives;
  args.n_native_symbols = sizeof kNatives / sizeof kNatives[0];
  if (!wasm_runtime_full_init(&args)) { fprintf(stderr, "wamr: init failed\n"); return 0; }
  char err[256];
  wasm_module_t m = wasm_runtime_load(bytes, (uint32_t)n, err, sizeof err);
  if (!m) { fprintf(stderr, "wamr load: %s\n", err); return 0; }
  a->inst = wasm_runtime_instantiate(m, 256 * 1024, 0, err, sizeof err);
  if (!a->inst) { fprintf(stderr, "wamr instantiate: %s\n", err); return 0; }
  a->env = wasm_runtime_create_exec_env(a->inst, 256 * 1024);
  wasm_function_inst_t init = wasm_runtime_lookup_function(a->inst, "hod_init");
  if (!init || !wasm_runtime_call_wasm(a->env, init, 0, NULL)) {
    fprintf(stderr, "wamr hod_init: %s\n", wasm_runtime_get_exception(a->inst));
    return 0;
  }
  return g_handler >= 0;
}
static int aot_frame(Aot* a) {
  uint32_t argv[3];
  double dt = 1.0 / 60.0;
  argv[0] = 1;
  memcpy(&argv[1], &dt, 8);
  if (!wasm_runtime_call_indirect(a->env, (uint32_t)g_handler, 3, argv)) {
    fprintf(stderr, "wamr frame: %s\n", wasm_runtime_get_exception(a->inst));
    return 0;
  }
  return 1;
}

// ------------------------------------------------------------------------------------------------ timing
static int cmpd(const void* x, const void* y) {
  double a = *(const double*)x, b = *(const double*)y;
  return a < b ? -1 : a > b;
}
static double median(double* v, int n) {
  if (n <= 0) return 0;
  qsort(v, n, sizeof *v, cmpd);
  return n % 2 ? v[n / 2] : 0.5 * (v[n / 2 - 1] + v[n / 2]);
}

int main(int argc, char** argv) {
  if (argc < 3) { fprintf(stderr, "usage: bench_tiers <file> <wasm3|wasm3gas|aot> [key=value ...]\n"); return 2; }
  int runs = 1;
  for (int i = 3; i < argc; i++) {
    char* eq = strchr(argv[i], '=');
    if (!eq) continue;
    if (!strncmp(argv[i], "runs=", 5)) { runs = atoi(eq + 1); continue; }
    for (int k = 0; k < 11; k++)
      if ((size_t)(eq - argv[i]) == strlen(kKeys[k]) && !strncmp(argv[i], kKeys[k], eq - argv[i])) g_set[k] = atof(eq + 1);
  }
  FILE* f = fopen(argv[1], "rb");
  if (!f) { fprintf(stderr, "can't read %s\n", argv[1]); return 2; }
  fseek(f, 0, SEEK_END);
  long n = ftell(f);
  fseek(f, 0, SEEK_SET);
  uint8_t* bytes = (uint8_t*)malloc(n);
  fread(bytes, 1, n, f), fclose(f);
  const char* tier = argv[2];
  int is_aot = !strcmp(tier, "aot"), gas = !strcmp(tier, "wasm3gas");
  if (!is_aot && !gas && strcmp(tier, "wasm3")) { fprintf(stderr, "tier: wasm3, wasm3gas or aot\n"); return 2; }

  int lead = (int)g_set[0], gap = (int)g_set[1], win = (int)g_set[2], only = (int)g_set[10];
  int nwin = only ? 1 : 5;
  int total = lead + nwin * (win + gap) + 2;
  double best[5], idle_best = 1e30;
  for (int w = 0; w < 5; w++) best[w] = 1e30;
  double* t = (double*)malloc(sizeof(double) * total);
  LARGE_INTEGER fq, a0, a1;
  QueryPerformanceFrequency(&fq);
  SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
  for (int run = 0; run < runs; run++) {
    W3 w3 = {0};
    Aot aot = {0};
    g_handler = -1;
    memset(g_sums, 0, sizeof g_sums);
    uint8_t* copy = (uint8_t*)malloc(n);   // (each run loads fresh bytes: WAMR may keep or patch the buffer)
    memcpy(copy, bytes, n);
    if (is_aot ? !aot_open(&aot, copy, n) : !w3_open(&w3, copy, n, gas)) return 1;
    for (int fr = 0; fr < total; fr++) {
      QueryPerformanceCounter(&a0);
      int ok = is_aot ? aot_frame(&aot) : w3_frame(&w3);
      QueryPerformanceCounter(&a1);
      if (!ok) return 1;
      t[fr] = (double)(a1.QuadPart - a0.QuadPart) * 1e6 / (double)fq.QuadPart;
    }
    // window k (0-based in plan order) spans frames [lead + k*(win+gap), +win); the module's frame count starts at 1
    double* buf = (double*)malloc(sizeof(double) * total);
    int ni = 0;
    for (int k = 0; k < nwin; k++) {
      int from = lead + k * (win + gap) + 1, wid = only ? only - 1 : k, m = 0;
      for (int fr = from + 2; fr < from + win - 1 && fr < total; fr++) buf[m++] = t[fr];   // (edges skipped)
      double md = median(buf, m);
      if (md < best[wid]) best[wid] = md;
    }
    for (int k = 0; k < nwin; k++) {   // the gaps after each window: the idle baseline
      int from = lead + k * (win + gap) + win + 3;
      for (int fr = from; fr < from + gap - 4 && fr < total; fr++) buf[ni++] = t[fr];
    }
    double id = median(buf, ni);
    if (id < idle_best) idle_best = id;
    free(buf);
    if (is_aot) wasm_runtime_destroy();
  }
  printf("tier=%s file=%s runs=%d idle_us=%.3f\n", tier, argv[1], runs, idle_best);
  for (int w = 0; w < 5; w++) {
    if (only && w != only - 1) continue;
    printf("RESULT %s %s median_us=%.3f net_us=%.3f sum=%s\n", tier, kWin[w], best[w], best[w] - idle_best,
           g_sums[w][0] ? g_sums[w] : "?");
  }
  return 0;
}
