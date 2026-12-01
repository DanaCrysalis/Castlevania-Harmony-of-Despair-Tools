// bh_move.h: the speed and jump modifiers' arithmetic (hod.modifier stat "speed" / "jump"; spec "v0.25: speed and
// jump"). Pure functions on the values features.h reads around each module update (hub row 0x82447D40), so the offline
// tests reach them. Research: speed_jump_re_2026-11-30.md (coordinator notes) and the recomp scan of the 12 modules.
//   speed: every module walks (and drifts in the air) with vx = ((body+392 + body+388) * 0.01 + 1) * body+316. The base
//     game never writes +388/+392 (only the body constructor zeroes them), so the engine writes +388 before each
//     player update and puts it back after. The chain's value is the walk in percent of stock: 100 + b388 + b392 in;
//     scale=2 doubles the walk, add=20 adds 20 percent points. Dashes, slides, bat/mist and soul moves keep their own
//     constants (not scaled).
//   jump: no shared field. Every module's ground jump enter copies its state object's +28 into body+340 (vy) and its
//     air jump enter the state object's +36 (one site each in all 12 modules, scanned 2026-11-30). After the update,
//     a vy that equals the current state object's +28 or +36 (exactly, or plus one gravity step when the integrator
//     ran after the enter) and differs from the vy before, in an update that entered a state (features.h checks: the
//     state number changed or its time went back), is a take-off: vy becomes k times it. The chain's value is
//     the take-off velocity in percent (100 in; scale=1.25 -> k 1.25, about 1.56x the height), the same quantity as a
//     host character's move.jump_velocity (which scales the state object's +28 at spawn: the two multiply). Knockback,
//     soul impulses and jump kicks load other constants and are not scaled. A field a take-off came from holds k x
//     its value during each later update in that state (put back after), since the state's update may load it into vy
//     again: Simon's air jump does while jump is held (exe 835B970C), which left the double jump unscaled (runner 5).
//   attack_speed (v0.26, ATTACK_SPEED_RE.md): k (percent / 100, clamped 0.5-2) while the player attacks (ctrl+608, the
//     attack kind, 0-5, or the busy byte ctrl+597): the body sprite's rate (+32, written each draw by the exe's
//     82449C30) times k, the weapon sprite's rate times k inside its advance (824699B8 -> 823D31C8), and time in state
//     (ctrl+568) gets (k - 1) x dt more before each update. Hit boxes and motion ends follow the sprites.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>

namespace bh {

static const double kSpeedMaxPct = 1000, kJumpMaxK = 4;   // (the chain's results are clamped to 0-1000 % / k 0-4)
static const double kAttackMinK = 0.5, kAttackMaxK = 2;   // (attack_speed, spec v0.26: a faster k skips 1-tick hit frames)

// The value +388 must hold for the chain's result v (percent of the stock walk), given the native +392; v clamped
static inline float move_speed_field(float b392, double v) {
  if (!(v >= 0)) v = 0;   // (NaN too)
  if (v > kSpeedMaxPct) v = kSpeedMaxPct;
  return (float)(v - 100.0 - b392);
}
// k from the jump chain's result (percent)
static inline double move_jump_k(double v) {
  double k = v / 100.0;
  if (!(k >= 0)) k = 0;
  if (k > kJumpMaxK) k = kJumpMaxK;
  return k;
}
// attack_speed's k from its chain's result (percent; v0.26), clamped 0.5-2
static inline double move_attack_k(double v) {
  double k = v / 100.0;
  if (!(k >= kAttackMinK)) k = kAttackMinK;   // (NaN too)
  if (k > kAttackMaxK) k = kAttackMaxK;
  return k;
}
static inline uint32_t move_bits(float f) {
  uint32_t u;
  memcpy(&u, &f, 4);
  return u;
}
// A take-off this update from the state object's vy field `field` (its +28 or +36): vy before and after the update,
// g = body+348, dt the frame's seconds. On a take-off: *vy_new the vy to write and *dy what to add to y (+332: the
// integrator already moved y by field * dt when it ran after the enter)
static inline bool move_jump_takeoff(float vy_before, float vy_after, float field, float g, double dt, double k,
                                     float* vy_new, float* dy) {
  if (!(field < -1.0f) || !(k >= 0) || k == 1 || !std::isfinite(vy_after) || move_bits(vy_before) == move_bits(vy_after))
    return false;
  if (move_bits(vy_after) == move_bits(field)) {   // (the enter ran after the integrator: vy is the field itself)
    *vy_new = (float)(k * field);
    *dy = 0;
    return true;
  }
  // (the integrator ran after the enter: one gravity step on it; its own dt may differ a little from the frame's, so
  //  the step is measured, within 10 % of g * dt)
  double step = (double)vy_after - (double)field, want = (double)g * dt;
  if (!(dt > 0 && dt < 0.25 && g > 0 && std::isfinite(want)) || std::fabs(step - want) > 0.1 * want + 1e-3) return false;
  *vy_new = (float)(k * field + step);
  *dy = (float)((k - 1) * field * (step / g));
  return true;
}

// mp_regen (K7 C4 prep, DSS_PLAN G1): stats +0x2C is the natural MP regeneration per second, written by each
// character module's level/life init from its own constant (Simon's 1.0 at 836C1DCC; Dana's Nathan raised it there by
// +1.0). No exe code reads it (scan 2026-12-01: no lfs 44(rX) of a player's stats; the readers are in the modules), so
// the engine holds the field itself, once per player update (features.h behaviour_mp_regen): while a modifier
// applies, base x scale + add (0-10000) is written; a field that no longer holds what was written (a new init, an
// equipment change) gives the new base; once none applies the base goes back (only over the engine's own value). One
// record per stats block; a full table takes the record of a player that is gone (live() false), else that player
// is left alone (never a record lost while its value is still in the field, which would compound).
static const int kRegenHolds = 16;
static const double kRegenMax = 10000;
struct RegenHold {
  uint32_t stats, owner;   // (stats 0: a free record)
  float base, written;
};
struct RegenTable {
  RegenHold e[kRegenHolds];
  int n;
};
static inline RegenHold* regen_find(RegenTable& t, uint32_t stats) {
  for (auto& e : t.e)
    if (stats && e.stats == stats) return &e;
  return nullptr;
}
// the base the modifiers start from: the record's while the field still holds the engine's value, else the field
static inline float regen_base(const RegenHold* e, float cur) {
  return e && move_bits(cur) == move_bits(e->written) ? e->base : cur;
}
static inline float regen_value(double v) {
  if (!(v > 0)) return 0;   // (NaN too)
  return (float)(v < kRegenMax ? v : kRegenMax);
}
// After the chain: applies (a modifier matched; v its result from `base`). true with *out: write *out to the field.
template <class Live>
static bool regen_commit(RegenTable& t, uint32_t stats, uint32_t owner, float cur, float base, bool applies, double v,
                         Live live, float* out) {
  if (!stats || !std::isfinite(cur) || !std::isfinite(base)) return false;
  RegenHold* e = regen_find(t, stats);
  if (applies) {
    float f = regen_value(v);
    if (!e) {
      for (auto& r : t.e)
        if (!r.stats) {
          e = &r;
          break;
        }
      for (int i = 0; !e && i < kRegenHolds; i++)
        if (!live(t.e[i].owner, t.e[i].stats)) e = &t.e[i], t.n--;   // (a player that is gone: its record reused)
      if (!e) return false;   // (every record a live player's: this one isn't held)
      t.n++;
    }
    *e = {stats, owner, base, f};
    if (move_bits(f) == move_bits(cur)) return false;
    *out = f;
    return true;
  }
  if (!e) return false;
  bool ours = move_bits(cur) == move_bits(e->written);
  float b = e->base;
  *e = {};
  t.n--;
  if (!ours || move_bits(b) == move_bits(cur)) return false;
  *out = b;
  return true;
}

}  // namespace bh
