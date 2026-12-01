// Nathan's host mod in the real behaviour engine (CHARACTER_HOST_DESIGN.md H6): the folder the Mod Loader writes at
// Start (write_mod.py: make_hodmods.nathan_host_behaviour through behaviourmod.write_mods, seat 13) loaded by the
// engine's own load_mods against a mock game, then driven as charhost.h drives it (char_spawn, char_state). Players:
// 0x1000 this machine's Nathan (seat 13), 0x2000 a remote copy of him, 0x3000 this machine's Simon (10).
// By Dana (danacrysalis), ported with permission. usage: engine_test.exe <the folder holding behaviour\nathan>
#include <windows.h>
#include <cmath>
#include <cstdio>
#include <map>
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
static double g_atk = 50;   // (the game's attack value for the weapon in slot 0; <0: no weapon)

struct FakeP {
  uint32_t guest;
  bool local;
  int index, seat;
  double hp;
  std::map<uint64_t, double> mem;   // ((obj << 32) | off) -> value
};
static FakeP g_p[3];
static FakeP* fake(uint32_t g) {
  for (auto& p : g_p)
    if (p.guest == g) return &p;
  return nullptr;
}
static double& at(FakeP& p, int obj, uint32_t off) { return p.mem[((uint64_t)obj << 32) | off]; }
static int g_records;
static bool mock_call(void*, uint8_t*, GameFn fn, const uint64_t* a, int n, const double*, uint64_t* r3, double* f1) {
  if (fn == GF_SPAWN_EVENT && n == 8) return g_records++, true;
  if (fn == GF_ITEM_ROW) return g_atk >= 0 && r3 && (*r3 = 143, true);
  if (fn == GF_WEAPON_ATK) return g_atk >= 0 && f1 && (*f1 = g_atk, true);
  return false;
}
static bool mock_field(uint8_t* base, uint32_t g, int f, double* out) {
  FakeP* p = base == g_fake_base ? fake(g) : nullptr;
  if (!p) return false;
  switch (f) {
    case PF_HP: *out = p->hp; return true;
    case PF_HP_MAX: *out = 200; return true;
    case PF_MP: *out = 50; return true;
    case PF_LOCAL: *out = p->local; return true;
    case PF_ALIVE: *out = 1; return true;
    case PF_NUMBER: *out = p->index; return true;
    case PF_X: *out = 100; return true;
    case PF_Y: *out = 200; return true;
    case PF_FACING: *out = at(*p, charhost::FO_CTRL, 592) ? -1 : 1; return true;
    case PF_CHARACTER: *out = p->seat; return true;
    case PF_EQUIP0: *out = 0xC2; return true;
    default: return false;
  }
}
static int mock_players(uint8_t* base, uint32_t* out, int max) {
  int n = 0;
  for (auto& p : g_p)
    if (base == g_fake_base && n < max) out[n++] = p.guest;
  return n;
}
static std::vector<StrikeReq> g_hits;
static int mock_strike(void*, uint8_t* base, const StrikeReq& r) { return base == g_fake_base ? (g_hits.push_back(r), 1) : 0; }
static std::vector<std::string> g_cues;
static int mock_sound(void*, uint8_t* base, const char* cue, double, double) {
  if (base != g_fake_base) return -1;
  g_cues.push_back(cue);
  return 1;
}
static bool mock_host_rd(uint8_t* base, uint32_t g, int obj, uint32_t off, int, double* out) {
  FakeP* p = base == g_fake_base ? fake(g) : nullptr;
  if (!p) return false;
  *out = at(*p, obj, off);
  return true;
}
static bool mock_host_wr(uint8_t* base, uint32_t g, int obj, uint32_t off, int, double v) {
  FakeP* p = base == g_fake_base ? fake(g) : nullptr;
  if (!p) return false;
  at(*p, obj, off) = v;
  return true;
}
static void players_reset() {
  for (int i = 0; i < 3; i++) {
    g_p[i].guest = 0x1000u * (i + 1);
    g_p[i].local = i != 1;
    g_p[i].index = i;
    g_p[i].seat = i == 2 ? 10 : 13;
    g_p[i].hp = 100;
    g_p[i].mem.clear();
    at(g_p[i], charhost::FO_CTRL, 572) = 1;      // state: stand
    at(g_p[i], charhost::FO_CTRL, 584) = 2;      // motion request
    at(g_p[i], charhost::FO_CTRL, 308) = 0;      // air_mode: ground
    at(g_p[i], charhost::FO_BODY, 316) = 90;     // walk_base
    at(g_p[i], charhost::FO_JUMP, 28) = -290;    // jump_vy
    at(g_p[i], charhost::FO_CTRL, 708) = 313.6;  // jump_g
  }
}
static void frame(double dt = 1.0 / 60) {
  ev_frame_mark();
  for (auto& p : g_p) {
    GameScope s(&g_ctx_tag, g_fake_base);
    ev_before_update(dt, p.guest, p.index);
    ev_player_update(dt, p.guest, p.index, 100.f);
  }
}
static LoadedMod* find(const char* id) {
  for (int i = 0; i < g_nmods; i++)
    if (!strcmp(g_mods[i]->mod.id, id)) return g_mods[i];
  return nullptr;
}
static bool has(const char* s) { return g_log.find(s) != std::string::npos; }
static CharRun state(int who, int phase, int base, int other = 0) {
  GameScope s(&g_ctx_tag, g_fake_base);
  return char_state(g_p[who].guest, g_p[who].index, g_p[who].seat, phase, base, other, 1.0 / 60);
}
static void spawn(int who) {
  GameScope s(&g_ctx_tag, g_fake_base);
  char_spawn(g_p[who].guest, g_p[who].index, g_p[who].seat);
}
static bool count(const char* cue, int n) {
  int k = 0;
  for (auto& s : g_cues) k += s == cue;
  return k == n;
}

int main(int argc, char** argv) {
  setvbuf(stdout, nullptr, _IONBF, 0);
  if (argc < 2) {
    printf("usage: engine_test.exe <folder with behaviour\\nathan>\n");
    return 2;
  }
  thread_init();
  clock_calibrate();
  handles_init(g_handles, 1u << 16);
  g_game = {};
  g_game.call = &mock_call;
  g_game.field = &mock_field;
  g_game.players = &mock_players;
  g_game.strike = &mock_strike;
  g_game.sound = &mock_sound;
  g_game.host_rd = &mock_host_rd;
  g_game.host_wr = &mock_host_wr;
  players_reset();
  SetEnvironmentVariableA("HOD_BEHAVIOUR", "nathan");
  SetEnvironmentVariableA("HOD_FEATURE_DATA", argv[1]);
  CHECK(load_mods(1, sink) == 1, "load: the Mod Loader's folder loads (main.lua, settings, motions, commands, characters)");
  LoadedMod* m = find("nathan");
  CHECK(m && !m->mod.off.load(), "load: the mod is on");
  if (!m || m->mod.off.load()) {
    printf("--- log\n%s---\n", g_log.c_str());
    return 1;
  }
  HostChar& c = m->mod.chars[0];
  CHECK(!strcmp(c.name, "nathan") && c.seat == 13 && char_seat_template(13) &&
        !strcmp(char_seat_template(13)->name, "simon"), "host: nathan on seat 13, host:simon");
  // (1) named motions: "tackle" takes host:simon's first free id, the held spins are remaps
  CHECK(c.nmotions == 3 && !strcmp(c.motions[0].name, "tackle") && c.motions[0].id == 193 && c.motions[0].anim == 26 &&
        !c.motions[0].remap, "motions: tackle -> free id 193, body slot 26");
  CHECK(c.motions[1].remap && c.motions[1].id == 191 && c.motions[1].anim == 28 && c.motions[2].remap &&
        c.motions[2].id == 192 && c.motions[2].anim == 29, "motions: held spins 191/192 remapped to slots 28/29");
  CHECK(c.nstates == 1 && !strcmp(c.states[0].id, "tackle") && c.states[0].slot == 0 && c.states[0].motion == 193,
        "state: tackle is slot 37 with motion 193");
  CHECK(char_state_motion(13, 37) == 193, "char_state_motion(13, 37) = 193");
  CharMotionWrite mw[8];
  CHECK(char_motion_writes(13, mw, 8) == 3, "the seat's motion table writes: 3");
  // (2) the commands and native_off keys from characters.json
  int32_t ty = 0, art = 0;
  CHECK(char_command(13, 0, &ty, &art) && ty == 10 && art == 11, "command 0 -> Martial Art 11, type 10");
  CHECK(!char_command(13, 1, &ty, &art), "command 1: the native answer");
  CHECK(char_off_groups(13) != 0, "native_off: weapon_y off");
  // spawn: the native voice muted on the seat
  spawn(0);
  spawn(1);
  spawn(2);
  CHECK(char_voice_muted(13) && !char_voice_muted(10), "spawn: Simon's native voice muted on seat 13 only");
  CHECK(m->mod.budget.char_owners.load() == 1u, "budget: one local owner (this machine's Nathan)");
  frame();
  // the Tackle: the game's command starter has set state 37 (enter, updates, exit)
  at(g_p[0], charhost::FO_CTRL, 576) = 1, at(g_p[0], charhost::FO_CTRL, 572) = 37;
  g_cues.clear();
  CHECK(state(0, 0, 37, 1) == CRUN_RAN, "tackle: enter ran");
  // (the pose: charhost.h's enter thunk writes char_state_motion(13, 37) = 193 into ctrl+584 before enter, checked above)
  CHECK(count("VX_NAT_S105", 1), "tackle: the dash cue VX_NAT_S105");
  int windup = 0, dash = 0, n = 0;
  g_hits.clear();
  double first_dash = 0;
  for (; n < 200 && at(g_p[0], charhost::FO_CTRL, 580) != 1; n++) {
    state(0, 1, 37);
    double vx = at(g_p[0], charhost::FO_BODY, 336);
    if (vx == 0 && !dash) windup++;
    if (vx >= 359.9) dash++, first_dash = first_dash ? first_dash : vx;
  }
  CHECK(windup >= 4 && windup <= 5, "tackle: 4-tick windup at no speed");
  CHECK(std::fabs(first_dash - 360) < 1e-3, "tackle: the dash at 4 walks (360 px/s)");
  CHECK(dash >= 21 && dash <= 22, "tackle: 0.35 s of dash");
  CHECK(at(g_p[0], charhost::FO_BODY, 344) == 0, "tackle: velocity writes zero the x acceleration");
  CHECK((int)g_hits.size() == dash && !g_hits.empty() && g_hits[0].power == 87 && g_hits[0].key == 0 &&
            g_hits[0].hw == 18 && g_hits[0].hh == 22 && std::fabs(g_hits[0].x - 114) < 1e-3,
        "tackle: one strike a dash frame, power floor(50 x 1.75) = 87, 14 px ahead");
  CHECK(at(g_p[0], charhost::FO_CTRL, 580) == 1 && std::fabs(n / 60.0 - 1.0833) < 2.0 / 60, "tackle: idle at 1.083 s");
  CHECK(state(0, 2, 37, 1) == CRUN_RAN && at(g_p[0], charhost::FO_BODY, 336) == 0, "tackle: exit stops him");
  // a remote copy: display plays the cue
  g_cues.clear();
  CHECK(state(1, 3, 37, -1) == CRUN_RAN && count("VX_NAT_S105", 1), "tackle: display on the remote copy plays the cue");
  // no attack value: no strike, one warn line
  g_atk = -1;
  at(g_p[0], charhost::FO_CTRL, 572) = 37;
  state(0, 0, 37, 1);
  g_hits.clear();
  for (int i = 0; i < 30; i++) state(0, 1, 37);
  CHECK(g_hits.empty() && has("no attack value"), "tackle: no attack value -> no strike, one log line");
  g_atk = 50;
  state(0, 2, 37, 1);
  // base voice: a jump from standing, a land, a hurt
  at(g_p[0], charhost::FO_CTRL, 572) = 1;
  frame();
  g_cues.clear();
  at(g_p[0], charhost::FO_CTRL, 572) = 11;
  frame();
  CHECK(count("VX_NAT_S101", 1), "voice: jump from the ground -> cue 101");
  at(g_p[0], charhost::FO_CTRL, 572) = 1;
  frame();
  CHECK(count("VX_NAT_S103", 1), "voice: landing -> cue 103");
  g_p[0].hp = 80;
  frame();
  CHECK(count("VX_NAT_S421", 1), "voice: a hurt -> cue 421");
  CHECK(!has("scripts stopped") && !m->mod.off.load(), "no fallback: the mod stays on");
  if (g_fail) printf("--- log\n%s---\n", g_log.c_str());
  printf("%d passed, %d failed\n", g_ok, g_fail);
  return g_fail ? 1 : 0;
}
