// HoD enemy AI: the bytecode interpreter compiled into a cloned enemy's module (tools/enemyai). It runs the AI the
// Enemy Maker compiled (hodlib/enemyai.py: HoD Script, the rule list and the state machine all end up here), one
// enemy, one frame per step(). The Python reference VM (enemyai.Vm) is the specification: keep both the same.
//
// The bytecode sits in the clone's reserved AI area (hodlib/enemyclone.AI_AREA), big-endian like everything in the
// guest image; it is read through a pointer the engine hands in. Nothing here allocates: the state lives in the
// enemy's own AiState (kept by the engine, one per enemy object).
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>

namespace hodai {

constexpr int kFps = 60;
constexpr int kOpsPerFrame = 2000;   // a state looping without a wait stops here for this frame
// an animation number from a script value: whole numbers in range, else -1 (nothing played); never UB on NaN/inf
inline int to_index(double v) { return v >= 0 && v < 1e6 ? int(v) : -1; }

constexpr int kMaxStates = 32, kMaxVars = 32, kMaxEverys = 255, kMaxStrings = 255, kStack = 64;
// Shots per enemy: at most kShotsPerFrame in one frame (Dracula's three-way spread is the most a preset fires at
// once) and kShotsPerSecond in any kFps frames in a row (each shot is a heap object in the game; a "shoot" in a loop
// with no wait, or in a rule that runs every frame, would ask for hundreds). A shoot over either cap is dropped: its
// values are still taken and the AI goes on. (enemyai.SHOTS_PER_FRAME / SHOTS_PER_SECOND: the same numbers)
constexpr int kShotsPerFrame = 3, kShotsPerSecond = 8;

// (ATTACK_OWN came last, after POP: every opcode before it keeps its number, so programs without it read the same.
// Its operand is one byte, the attack's number 1..4 (enemyai: `attack own N`). Only the base-game engine
// (hodai_exe.h, engine 2) carries it out; the DLC engine's Host keeps the default below, which does nothing, and the
// tools refuse `attack own` on a DLC base, so no DLC module is built with it)
enum Op : uint8_t {
  NUM, VAR, SETVAR, SENSOR, FUNC, BIN, NOT, NEG, JMP, JZ, GOTO, WAIT, EVERY, END,
  MOVE, GRAVITY, WALLS, LEASH, FACE, TURN, JUMP, ANIM, ATTACK, SHOOT, SPAWN, SAY, POP, ATTACK_OWN, EXT, OP_COUNT
};
// (EXT came after ATTACK_OWN, bytecode format 2: operands one byte id, one byte n. It pops n values (the first pushed
// first in args), calls Host::ext(id, args, n) and pushes its answer; a statement pops it. The ids: hodlib/enemyai.EXT
// (the specification), the same in both engines. A program that uses neither EXT nor the functions after MAX keeps
// format 1, so engines from before format 2 read it as before; they refuse a format-2 program, so such an enemy keeps
// its own AI, never a half-understood script)
enum Bin : uint8_t { ADD, SUB, MUL, DIV, MOD, LT, LE, GT, GE, EQ, NE, AND, OR };
// (SIN .. SIGN are format 2: degrees for sin / cos / atan2; randint(a, b) as the game's random integer, a whole number
// from a up to b - 1, b itself never: floor(a + (b - a) * r))
enum Func : uint8_t { CHANCE, RANDOM, ABS, MIN, MAX, SIN, COS, SQRT, ATAN2, FLOOR, ROUND, RANDINT, SIGN };
constexpr int kMaxExtArgs = 4;
// A cap for format 2's sounds and effects (each a game object or a mixer voice): at most kPerFrame a frame and
// kPerSecond in any kFps frames, per enemy; over it the action is dropped (the engines' Enemy::snd / fx;
// hodlib/enemyai.EXT_RATE: the same numbers, for the docs)
struct Rate {
  static constexpr int kPerFrame = 2, kPerSecond = 8;
  uint32_t frames[kPerSecond] = {};
  uint8_t n = 0, head = 0, this_frame = 0;
  uint32_t last = 0xFFFFFFFFu;
  bool allowed(uint32_t frame) {
    if (frame != last) { last = frame; this_frame = 0; }
    if (this_frame >= kPerFrame) return false;
    if (n >= kPerSecond && frame - frames[head] < uint32_t(kFps)) return false;
    this_frame++;
    if (n < kPerSecond) frames[n++] = frame;
    else { frames[head] = frame; head = uint8_t((head + 1) % kPerSecond); }
    return true;
  }
};
constexpr double kDeg = 3.14159265358979323846 / 180.0;

// The enemy in the game, as the AI sees it. The engine implements it with the enemy object and the game's services.
struct Host {
  virtual double sensor(int id) = 0;                 // ids: hodlib/enemyai.SENSOR_IDS order
  virtual void move(int mode, double speed) = 0;     // modes: enemyai.MOVES
  virtual void gravity(bool on) = 0;
  virtual void walls(bool on) = 0;
  virtual void leash(double range) = 0;
  virtual void face(int to) = 0;                    // enemyai.FACES
  virtual void turn() = 0;
  virtual void jump(double height) = 0;
  virtual void anim(int n) = 0;
  virtual void attack(int n) = 0;
  virtual void shoot(const char* name, double speed, double angle) = 0;
  virtual void spawn(const char* name, double dx, double dy) = 0;
  virtual void say(const char* text) = 0;
  virtual double random01() = 0;                     // [0, 1)
  virtual void time_in_state(double seconds) = 0;    // (for the sensor)
  // `attack own N`: the base-game class's own attack N (hodai_exe.h ExeHost::attack_own); nothing elsewhere
  virtual void attack_own(int /*n*/) {}
  // EXT id (hodlib/enemyai.EXT): a value or an action of format 2; an engine without it answers 0 and does nothing
  virtual double ext(int /*id*/, const double* /*args*/, int /*n*/) { return 0.0; }
};

// A loaded program (pointers into the bytecode blob).
struct Program {
  const uint8_t* code = nullptr;
  uint32_t code_len = 0;
  uint8_t nstates = 0, nvars = 0, neverys = 0, nstrings = 0;
  uint16_t starts[kMaxStates] = {};
  char strings[kMaxStrings][64] = {};

  // false when the blob is not this format's (the engine then leaves the enemy to its own AI)
  bool load(const uint8_t* blob, uint32_t size) {
    if (size < 12 || memcmp(blob, "HAI1", 4) || (blob[4] != 1 && blob[4] != 2)) return false;
    nstates = blob[5]; nvars = blob[6]; neverys = blob[7];
    if (!nstates || nstates > kMaxStates || nvars > kMaxVars) return false;
    uint32_t p = 8;
    for (int i = 0; i < nstates; i++, p += 2) {
      if (p + 2 > size) return false;
      starts[i] = uint16_t(blob[p] << 8 | blob[p + 1]);
    }
    if (p >= size) return false;
    nstrings = blob[p++];
    for (int i = 0; i < nstrings; i++) {
      if (p >= size) return false;
      uint8_t n = blob[p++];
      if (n > 63 || p + n > size) return false;
      memcpy(strings[i], blob + p, n);
      strings[i][n] = 0;
      p += n;
    }
    if (p + 2 > size) return false;
    code_len = uint32_t(blob[p] << 8 | blob[p + 1]);
    p += 2;
    if (p + code_len > size) return false;
    code = blob + p;
    for (int i = 0; i < nstates; i++)
      if (starts[i] >= code_len) return false;
    return true;
  }
};

// One enemy's AI state.
struct State {
  double time = 0, entered = 0, wait_until = 0;
  uint16_t pc = 0;
  uint8_t state = 0, sp = 0;
  bool dead = false;   // a damaged program stopped it (the engine then leaves the enemy alone)
  double stack[kStack] = {};
  double vars[kMaxVars] = {};
  double last[kMaxEverys] = {};
  // the shot caps: frames stepped, and the frames of the last kShotsPerSecond shots (a ring: shot_n used, shot_head
  // the oldest once full); kept across states, reset only by start()
  uint32_t frame = 0;
  uint32_t shot_frames[kShotsPerSecond] = {};
  uint8_t shot_n = 0, shot_head = 0;
};

inline double be_f32(const uint8_t* p) {
  uint32_t u = uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3];
  float f;
  memcpy(&f, &u, 4);
  return double(f);
}

inline void enter(const Program& prg, State& s, int n) {
  s.state = uint8_t(n);
  s.pc = prg.starts[n];
  s.sp = 0;
  s.entered = s.time;
  s.wait_until = 0;
  for (int i = 0; i < prg.neverys; i++) s.last[i] = -1e9;   // (an "every" is due at once in a new state)
}

inline void start(const Program& prg, State& s) {
  s = State();
  enter(prg, s, 0);
}

// One frame. Every read is bounds-checked: a damaged program stops (s.dead) instead of reading past the blob.
inline void step(const Program& prg, State& s, Host& h) {
  if (s.dead) return;
  s.frame++;
  s.time += 1.0 / kFps;
  h.time_in_state(s.time - s.entered);
  if (s.time < s.wait_until) return;
  const uint8_t* c = prg.code;
  const uint32_t n = prg.code_len;
  auto fail = [&]() { s.dead = true; };
  auto need = [&](uint32_t k) { return s.pc + k <= n; };
  auto push = [&](double v) {
    if (s.sp >= kStack) { fail(); return; }
    s.stack[s.sp++] = v;
  };
  auto pop = [&]() -> double {
    if (!s.sp) { fail(); return 0.0; }
    return s.stack[--s.sp];
  };
  int shots = 0;   // (this frame's)
  auto shot_allowed = [&]() {   // the caps (kShotsPerFrame, kShotsPerSecond); true: the shot is counted
    if (shots >= kShotsPerFrame) return false;
    if (s.shot_n >= kShotsPerSecond && s.frame - s.shot_frames[s.shot_head] < uint32_t(kFps)) return false;
    shots++;
    if (s.shot_n < kShotsPerSecond) {
      s.shot_frames[s.shot_n++] = s.frame;
    } else {
      s.shot_frames[s.shot_head] = s.frame;
      s.shot_head = uint8_t((s.shot_head + 1) % kShotsPerSecond);
    }
    return true;
  };
  for (int ops = 0; ops < kOpsPerFrame && !s.dead; ops++) {
    if (!need(1)) return fail();
    uint8_t op = c[s.pc++];
    switch (op) {
      case NUM:
        if (!need(4)) return fail();
        push(be_f32(c + s.pc)); s.pc += 4; break;
      case VAR:
        if (!need(1) || c[s.pc] >= prg.nvars) return fail();
        push(s.vars[c[s.pc++]]); break;
      case SETVAR:
        if (!need(1) || c[s.pc] >= prg.nvars) return fail();
        s.vars[c[s.pc++]] = pop(); break;
      case SENSOR:
        if (!need(1)) return fail();
        push(h.sensor(c[s.pc++])); break;
      case FUNC: {
        if (!need(1)) return fail();
        uint8_t f = c[s.pc++];
        if (f == CHANCE) { double p = pop(); push(h.random01() * 100.0 < p ? 1.0 : 0.0); }
        else if (f == RANDOM) { double b = pop(), a = pop(); push(a + (b - a) * h.random01()); }
        else if (f == ABS) push(std::fabs(pop()));
        else if (f == MIN || f == MAX) { double b = pop(), a = pop(); push(f == MIN ? (a < b ? a : b) : (a > b ? a : b)); }
        else if (f == SIN) push(std::sin(pop() * kDeg));
        else if (f == COS) push(std::cos(pop() * kDeg));
        else if (f == SQRT) { double a = pop(); push(a > 0 ? std::sqrt(a) : 0.0); }
        else if (f == ATAN2) { double x = pop(), y = pop(); push(x == 0 && y == 0 ? 0.0 : std::atan2(y, x) / kDeg); }
        else if (f == FLOOR) push(std::floor(pop()));
        else if (f == ROUND) push(std::floor(pop() + 0.5));
        else if (f == RANDINT) { double b = pop(), a = pop(); push(b > a ? std::floor(a + (b - a) * h.random01()) : std::floor(a)); }
        else if (f == SIGN) { double a = pop(); push(a > 0 ? 1.0 : a < 0 ? -1.0 : 0.0); }
        else return fail();
        break;
      }
      case BIN: {
        if (!need(1)) return fail();
        uint8_t o = c[s.pc++];
        double b = pop(), a = pop(), r = 0;
        switch (o) {
          case ADD: r = a + b; break;
          case SUB: r = a - b; break;
          case MUL: r = a * b; break;
          case DIV: r = b != 0 ? a / b : 0; break;
          case MOD: r = b != 0 ? std::fmod(a, b) : 0; if (r != 0 && (r < 0) != (b < 0)) r += b; if (r == 0) r = b != 0 ? std::copysign(0.0, b) : 0.0; break;   // (as Python's %: a zero takes the divisor's sign)
          case LT: r = a < b; break;
          case LE: r = a <= b; break;
          case GT: r = a > b; break;
          case GE: r = a >= b; break;
          case EQ: r = a == b; break;
          case NE: r = a != b; break;
          default: return fail();
        }
        push(r);
        break;
      }
      case NOT: push(pop() != 0 ? 0.0 : 1.0); break;
      case NEG: push(-pop()); break;
      case JMP:
      case JZ: {
        if (!need(2)) return fail();
        uint16_t t = uint16_t(c[s.pc] << 8 | c[s.pc + 1]);
        s.pc += 2;
        if (t > n) return fail();
        if (op == JMP || pop() == 0) s.pc = t;
        break;
      }
      case GOTO: {
        if (!need(2)) return fail();
        uint16_t t = uint16_t(c[s.pc] << 8 | c[s.pc + 1]);
        if (t >= prg.nstates) return fail();
        enter(prg, s, t);
        return;   // (the new state starts next frame)
      }
      case WAIT: {
        double w = pop();
        s.wait_until = s.time + (w > 0 ? w : 0);
        return;
      }
      case EVERY: {
        if (!need(1) || c[s.pc] >= prg.neverys) return fail();
        uint8_t slot = c[s.pc++];
        double period = pop();
        bool due = s.time - s.last[slot] >= period;
        if (due) s.last[slot] = s.time;
        push(due ? 1.0 : 0.0);
        break;
      }
      case END:
        s.pc = prg.starts[s.state];
        s.sp = 0;
        return;
      case POP: pop(); break;
      case MOVE: {
        if (!need(1)) return fail();
        uint8_t mode = c[s.pc++];
        h.move(mode, pop());
        break;
      }
      case GRAVITY:
      case WALLS:
      case FACE: {
        if (!need(1)) return fail();
        uint8_t v = c[s.pc++];
        if (op == GRAVITY) h.gravity(v != 0);
        else if (op == WALLS) h.walls(v != 0);
        else h.face(v);
        break;
      }
      case TURN: h.turn(); break;
      case LEASH: h.leash(pop()); break;
      case JUMP: h.jump(pop()); break;
      case ANIM: h.anim(to_index(pop())); break;
      case ATTACK: h.attack(to_index(pop())); break;
      case SHOOT: {
        if (!need(1) || c[s.pc] >= prg.nstrings) return fail();
        const char* name = prg.strings[c[s.pc++]];
        double angle = pop(), speed = pop();
        if (shot_allowed()) h.shoot(name, speed, angle);   // (over a cap: dropped, the AI goes on)
        break;
      }
      case ATTACK_OWN: {   // (counted by the shot caps as a shoot is: it makes the class's own projectile)
        if (!need(1)) return fail();
        uint8_t k = c[s.pc++];
        if (shot_allowed()) h.attack_own(k);
        break;
      }
      case SPAWN: {
        if (!need(1) || c[s.pc] >= prg.nstrings) return fail();
        const char* name = prg.strings[c[s.pc++]];
        double dy = pop(), dx = pop();
        h.spawn(name, dx, dy);
        break;
      }
      case SAY:
        if (!need(1) || c[s.pc] >= prg.nstrings) return fail();
        h.say(prg.strings[c[s.pc++]]);
        break;
      case EXT: {
        if (!need(2)) return fail();
        uint8_t id = c[s.pc], k = c[s.pc + 1];
        s.pc += 2;
        if (k > kMaxExtArgs || k > s.sp) return fail();
        double a[kMaxExtArgs] = {};
        for (int i = k - 1; i >= 0; i--) a[i] = pop();
        double r = h.ext(id, a, k);
        push(std::isfinite(r) ? r : 0.0);
        break;
      }
      default:
        return fail();
    }
  }
}

}  // namespace hodai
