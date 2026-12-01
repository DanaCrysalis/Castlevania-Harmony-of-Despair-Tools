// proof-bench, offline: loads one bench mod (bench-lua or bench-wasm) with the real behaviour engine against a mock game
// (one local player, hod.get answers from a table) and drives frames as the engine's own frame hooks do, timing every
// frame with QueryPerformanceCounter. OFFLINE numbers only: no game, no render, no other mods; the engine's real
// handler path (locks, budget counting, the time guard) is included, the game's own work is not.
// Prints "RESULT <mod> <window> frames=N mean_us=.. median_us=.. min_us=.. p95_us=.. sum=<checksum>" per window (the
// idle gaps as "idle"), the engine's budget lines, and "FRAMES total=N". usage: engine_test.exe <data folder> <mod id>
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <vector>
#include "../../../bh_thread.h"
#include "../../../bh_engine.h"

using namespace bh;
static std::string g_log;
static std::vector<std::string> g_lines;
static void sink(const char* line) {
  g_log += line;
  g_log += "\n";
  g_lines.push_back(line);
}
static uint8_t g_fake_base[16];
static int g_ctx_tag;
static const uint32_t kPlayer = 0x1000;

static bool mock_field(uint8_t* base, uint32_t g, int f, double* out) {
  if (base != g_fake_base || g != kPlayer) return false;
  switch (f) {
    case PF_HP: *out = 100; return true;
    case PF_HP_MAX: *out = 200; return true;
    case PF_MP: *out = 50; return true;
    case PF_LOCAL: *out = 1; return true;
    case PF_ALIVE: *out = 1; return true;
    case PF_NUMBER: *out = 0; return true;
    case PF_X: *out = 123.5; return true;
    case PF_Y: *out = 200.25; return true;
    default: return false;
  }
}
static int mock_players(uint8_t* base, uint32_t* out, int max) {
  if (base != g_fake_base || max < 1) return 0;
  out[0] = kPlayer;
  return 1;
}
static bool mock_call(void*, uint8_t*, GameFn, const uint64_t*, int, const double*, uint64_t*, double*) { return false; }

static double qpc_us(int64_t d) { return (double)d * 1000.0 / g_clock.qpc_per_ms; }

int main(int argc, char** argv) {
  setvbuf(stdout, nullptr, _IONBF, 0);
  if (argc < 3) {
    printf("usage: engine_test.exe <data folder holding behaviour\\<mod>> <mod id>\n");
    return 2;
  }
  thread_init();
  clock_calibrate();
  handles_init(g_handles, 1u << 16);
  g_game = {};
  g_game.call = &mock_call;
  g_game.field = &mock_field;
  g_game.players = &mock_players;
  SetEnvironmentVariableA("HOD_BEHAVIOUR", argv[2]);
  SetEnvironmentVariableA("HOD_FEATURE_DATA", argv[1]);
  if (load_mods(1, sink) != 1) {
    printf("load failed\n%s", g_log.c_str());
    return 1;
  }
  {
    GameScope s(&g_ctx_tag, g_fake_base);
    ev_stage_start();
  }
  // frames: time each one, tag it with the window the script says it is in (from its BEGIN/END log lines)
  std::map<std::string, std::vector<double>> win;   // window name -> frame times (us)
  std::map<std::string, std::string> sums;
  std::string cur = "idle";
  size_t seen = 0;
  bool done = false;
  int total = 0;
  const int kMax = 6000;
  for (int n = 0; n < kMax && !done; n++, total++) {
    int64_t t0 = qpc_now();
    ev_frame_mark();
    {
      GameScope s(&g_ctx_tag, g_fake_base);
      ev_before_update(1.0 / 60, kPlayer, 0);
      ev_player_update(1.0 / 60, kPlayer, 0, 100.f);
    }
    double us = qpc_us(qpc_now() - t0);
    // (the frame that logs BEGIN belongs to its window; the frame that logs END is idle)
    bool began = false;
    std::string next = cur;
    for (; seen < g_lines.size(); seen++) {
      const std::string& l = g_lines[seen];
      size_t b = l.find(": BEGIN ");
      if (b != std::string::npos) {
        next = l.substr(b + 8, l.find(' ', b + 8) - b - 8);
        began = true;
      }
      size_t e = l.find(": END ");
      if (e != std::string::npos) {
        std::string nm = l.substr(e + 6, l.find(' ', e + 6) - e - 6);
        size_t s = l.find("sum=");
        sums[nm] = s == std::string::npos ? "?" : l.substr(s + 4);
        next = "idle";
      }
      if (l.find(": DONE") != std::string::npos) done = true;
    }
    if (began) cur = next;
    win[cur].push_back(us);
    if (!began) cur = next;
  }
  {
    GameScope s(&g_ctx_tag, g_fake_base);
    ev_stage_end();
  }
  for (auto& kv : win) {
    std::vector<double>& v = kv.second;
    if (v.empty()) continue;
    std::sort(v.begin(), v.end());
    double sum = 0;
    for (double x : v) sum += x;
    printf("RESULT %s %s frames=%d mean_us=%.1f median_us=%.1f min_us=%.1f p95_us=%.1f sum=%s\n", argv[2], kv.first.c_str(),
           (int)v.size(), sum / v.size(), v[v.size() / 2], v[0], v[(size_t)(v.size() * 0.95)],
           sums.count(kv.first) ? sums[kv.first].c_str() : "-");
  }
  printf("FRAMES total=%d done=%d\n", total, (int)done);
  printf("--- engine log\n");
  for (auto& l : g_lines) printf("%s\n", l.c_str());
  return done ? 0 : 1;
}
