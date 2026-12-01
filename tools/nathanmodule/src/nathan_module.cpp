// Nathan's DSS inside his own player module (CVHDmods Nathan port, step N3;
// docs/research/NATHAN_PORT.md 2.3, 2.7). Strong overrides of the module's
// generated weak functions (originals stay callable as __imp__sub_*), compiled
// into harmonyrecomp_dlltest12.dll by hodlib/playermodule.py (extra sources).
// From Dana's mods/nathan/src/nathan_dss.cpp (CVHDmods), with the port's
// changes: no thread_local (ReplayScope in the player block), Alive = HP > 0,
// healing through the game's recovery, X1 collider stubs (below), X5 (Pluto +
// Manticore half-cost sub-weapons as a refund after the native update), the
// Tackle paid once (by the command starter 836DD610, not again in BeginTackle),
// X4 and C2 in the headers. NATHAN_MODULE_HEADER is the module's generated header.
#include NATHAN_MODULE_HEADER
#include "nathan_audio_guest.h"
#include "nathan_card_swap_guest.h"
#include "nathan_uranus_guest.h"
#include "nathan_progress_guest.h"
#include "nathan_projectiles_guest.h"
#include "nathan_tackle_guest.h"

using namespace harmony::nathan;

namespace {
// Online co-op, owner side (see LocalPlayer in nathan_dss_guest.h): announce
// an event as a native replicate-only spawn event (8244CA98 kind 11 / sub 1).
// HoD queues it for the other machines only for the local player in a
// network game; in single player it does nothing. The callee reads three
// stack arguments, so it gets a fresh zeroed frame below the live stack.
void Announce(PPCContext& ctx,uint8_t* base,uint32_t player,uint32_t id) {
  const auto owner=Owner(base,player);
  if(!owner || !LocalPlayer(base,player)) return;
  PPCContext call=ctx;
  const uint32_t sp=(ctx.r1.u32-0x400)&~15u;
  std::memset(base+sp,0,0x100);
  call.r1.u64=sp;call.r3.u64=owner;call.r4.u64=id&0xFFFF;call.r5.u64=11;call.r6.u64=1;
  call.r7.u64=0;call.r8.u64=0;call.r9.u64=kNetTagA;call.r10.u64=kNetTagB;call.f1.f64=0;
  rex::runtime::ResolveIndirectFunction(0x8244CA98)(call,base);
}
// Once per update of the local Nathan: the DSS state (pair and pair level, or
// off) whenever it changes and every 2 s while on (a copy that missed it
// catches up; the copy ignores a repeat), and the attack button while DSS is
// on (familiars, the Mars combo and charge follow it on every machine).
// Uranus is not repeated: its "on" starts the summon.
void AnnounceFrame(PPCContext& ctx,uint8_t* base,uint32_t player,uint32_t held,float dt) {
  const auto s=Load(base,player);
  const bool on=s.enabled && !s.Direct() && s.attribute<10 && ActiveDss(base,player,s);
  const unsigned level=std::clamp(unsigned(PairLevel(base,player)),1u,kCardCopyCap);
  const auto state=on ? NetId(kNetOn,s.action,s.attribute,level) : NetId(kNetOff);
  float resend=Float(base,player+kNet+96)-(dt>0 && dt<=.1f ? dt : 1.0f/60);
  if(state!=Read(base,player+kNet+92) || (on && s.action!=kActionUranus && resend<=0)) {
    Announce(ctx,base,player,state);Write(base,player+kNet+92,state);resend=2;
  }
  Float(base,player+kNet+96,resend);
  const uint32_t attack=on && (held&kAttackButton) ? 1 : 0;
  if(attack!=Read(base,player+kNet+100)) {Announce(ctx,base,player,NetId(kNetAttack,0,0,attack));Write(base,player+kNet+100,attack);}
}
// Copy side: apply the events its owner announced, in order, with no MP spent
// (ReplayScope). Returns the owner's attack button for this update (held, and
// the press itself once) in place of input the copy does not have.
struct NetInput {uint32_t held=0,pressed=0;};
NetInput ReceiveEvents(PPCContext& ctx,uint8_t* base,uint32_t player) {
  const ReplayScope replay(base,player,true);
  const auto written=Read(base,player+kNet);
  auto read=Read(base,player+kNet+4);
  if(written-read>kNetQueue) read=written-kNetQueue;
  for(;read!=written;++read) {
    const auto id=Read(base,player+kNet+8+(read%kNetQueue)*4);
    const unsigned type=id>>12&15,a=id>>8&15,b=id>>4&15,c=id&15;
    auto s=Load(base,player);
    auto pair=[&]{Write(base,player+kNet+72,a<=kActionNeptune ? a : kActionUnavailable);Write(base,player+kNet+76,b<10 ? b : 10);};
    switch(type) {
      case kNetOn:
        pair();Float(base,player+kNet+80,c>=1 && c<=kCardCopyCap ? float(c) : 1);
        if(!(s.enabled && s.action==a && s.attribute==b)) {
          s.Select(b,a);s.enabled=1;s.pulse_time=0;s.fade_remaining=0;
          s.cast_remaining=a==kActionUranus ? kSummonSeconds : kCastSeconds;
        }
        Save(base,player,s);break;
      case kNetOff:
        s.Disable();Save(base,player,s);Write(base,player+kNet+84,0);Write(base,player+kNet+88,0);break;
      case kNetCast:
        pair();s.Select(b,a);
        if(DirectCast(ctx,base,player,s)) Sound(ctx,base,player,300);
        Save(base,player,s);break;
      case kNetSwing:
        RecordDssSwing(base,player,(c&2) ? 1 : 0);
        if((c&1) && s.enabled && s.action==a && s.attribute==b) {
          s.paid_swing=1;s.hold_time=0;Save(base,player,s);
          SwingProjectile(ctx,base,player,s);
        }
        SwingSound(ctx,base,player);break;
      case kNetAttack:
        if((c&1) && !Read(base,player+kNet+84)) Write(base,player+kNet+88,1);
        Write(base,player+kNet+84,c&1);break;
      case kNetSubweapon:
        AdditionalSubweaponShot(ctx,base,player,c);break;
    }
  }
  Write(base,player+kNet+4,read);
  NetInput input;
  if(Read(base,player+kNet+84)) input.held=kAttackButton;
  if(Read(base,player+kNet+88)) {input.pressed=kAttackButton;input.held|=kAttackButton;Write(base,player+kNet+88,0);}
  return input;
}
}

// Tackle Martial Art (see nathan_tackle_guest.h). Entry 268: Simon's only
// command (index 0) is answered as Nathan's Martial Art instead of the VK shot.
REX_EXTERN(sub_836D4638) {
  if(ctx.r4.u32==kTackleCommand && ctx.r5.u32 && ctx.r6.u32) {
    Write(base,ctx.r6.u32,kTackleArt);Write(base,ctx.r5.u32,kMartialArtType);return;
  }
  __imp__sub_836D4638(ctx,base);
}
// State 37 (the command state): enter / update / exit, for Nathan's row only.
REX_EXTERN(sub_836D16C8) {
  const auto player=Read(base,ctx.r3.u32+4);
  if(!TackleIndex(base,player)) {__imp__sub_836D16C8(ctx,base);return;}
  const ReplayScope replay(base,player,!LocalPlayer(base,player));  // a copy's dash was paid by its owner
  BeginTackle(ctx,base,ctx.r3.u32);
}
REX_EXTERN(sub_836D17A8) {
  const auto state=ctx.r3.u32,player=Read(base,state+4);
  if(!TackleIndex(base,player)) {__imp__sub_836D17A8(ctx,base);return;}
  const ReplayScope replay(base,player,!LocalPlayer(base,player));
  UpdateTackle(ctx,base,state);
}
// The command starter (836DD610, called by the neutral states' updates inside
// the native player update): with the request flag set and MP >= the request's
// cost (player+0x178) it queues the command's state and pays the cost (player
// vtable 0x94 with -cost), returning 1. For the Tackle's row that payment is the
// Tackle's price (BeginTackle no longer pays it again): record it, so the MP
// windows don't count it as a sub-weapon throw.
REX_EXTERN(sub_836DD610) {
  const auto player=Read(base,ctx.r3.u32+4);
  const auto stats=TackleIndex(base,player) ? Read(base,player+88) : 0;
  const float before=stats ? Float(base,stats+8) : 0;
  __imp__sub_836DD610(ctx,base);
  if(stats && ctx.r3.u8) {
    const float paid=before-Float(base,stats+8);
    if(paid>0) Float(base,player+kTacklePaid,Float(base,player+kTacklePaid)+paid);
  }
}
REX_EXTERN(sub_836D18B8) {
  const auto player=Read(base,ctx.r3.u32+4);
  if(player) {Write(base,player+kTackle,0);Write(base,player+kTackle+12,0);}
  __imp__sub_836D18B8(ctx,base);
}

REX_EXTERN(sub_836D0000) {
  const uint32_t alloc=ctx.r3.u32;
  Write(base,0x836F1330,alloc); Write(base,0x836F1334,ctx.r4.u32);
  if (!alloc) { ctx.r3.u64=0; return; }
  ctx.r3.u64=kSize;
  REX_CALL_INDIRECT_FUNC(alloc);
  if (!ctx.r3.u32) return;
  const auto player=ctx.r3.u32;
  __imp__sub_836D1948(ctx,base);
  Save(base,player,{}); ResetSummon(base,player); ResetProgress(base,player); InitSounds(base,player);
  ResetProjectiles(base,player); ResetNet(base,player); ResetTail(base,player);
  Write(base,player,kVtable);
  ctx.r3.u64=player;
}

// Natural MP regeneration is stats +0x2C (MP per second), which this native
// init sets from the module constant 836C1DCC (1.0, Simon's rate). Nathan
// regenerates like Yoko and Charlotte: the base is raised by the difference,
// so any equipment bonus already in the field is kept.
constexpr uint32_t kNativeMpRegen=0x836C1DCC;
REX_EXTERN(sub_836D00F8) {
  const auto regen_player=ctx.r3.u32;
  InitSounds(base,ctx.r3.u32);
  ResetSummon(base,ctx.r3.u32);
  ResetProjectiles(base,ctx.r3.u32);
  Save(base,ctx.r3.u32,{}); // each level/life starts with DSS disabled
  ResetNet(base,ctx.r3.u32); // and with nothing announced or replayed
  ResetTail(base,ctx.r3.u32);
  Write(base,ctx.r3.u32+kTackleGranted,0); // grant check once per level (GrantTackle)
  __imp__sub_836D00F8(ctx,base);
  const auto stats=Read(base,regen_player+88);
  if(stats) Float(base,stats+0x2C,Float(base,stats+0x2C)+kMpRegenPerSecond-Float(base,kNativeMpRegen));
}

REX_EXTERN(sub_836D11B8) {
  const auto player=ctx.r3.u32, table=ctx.r4.u32;
  __imp__sub_836D11B8(ctx,base);
  auto s=Load(base,player); s.motion_table=table; Save(base,player,s);
  Animations(base,s); // caller owns a persistent per-player copy at entity+0x74
}

// X5, the other half: in game (2026-11-24) a sub-weapon's MP is spent outside
// the native player update (after it), so the refund around that call never
// sees it. MP is marked at the end of each update, with that update's buttons;
// what went missing by the next update is a throw made after it. While Pluto +
// Manticore is active half of it is refunded (with that pair nothing else of
// Nathan's spends MP there: the upkeep drain and paid swings fall inside the
// update, before the mark). Pluto + Serpent's second sub-weapon reads the same
// drop (Throw), with the marked update's buttons for the slot and its pair
// (a card swap at the next update doesn't change what the throw was made with).
// A drop of half an MP counts: a 1 MP cost read a little short is still seen.
// The Tackle's Martial Art cost is no throw (Dana discounted only the sub-weapon
// rows): what it paid in a window (kTacklePaid, recorded by the 836DD610 wrapper,
// or BeginTackle for a row without a cost) is taken out of that window's drop.
constexpr uint32_t kMpMark=7848,kMpMarked=7852;   // (between the net block and the summon contacts)
constexpr uint32_t kMarkedFlag=0x80000000u;        // kMpMarked: flag | kMarkedSerpent | that update's held buttons (low 16 bits)
constexpr uint32_t kMarkedSerpent=0x40000000u;     // (Pluto + Serpent active at that update)
constexpr float kMinThrow=.5f;
static_assert(kMpMark==kNet+kNetBytes && kMpMarked+4<=kSummonContacts && kTacklePaid+4<=kNet);
static float TakeTacklePaid(uint8_t* base,uint32_t player) {
  const float paid=Float(base,player+kTacklePaid);Float(base,player+kTacklePaid,0);
  return paid>0 && paid<=1000 ? paid : 0;
}
struct Throw {float spent=0;uint32_t held=0;bool serpent=false;};
static Throw SpentBetweenUpdates(uint8_t* base,uint32_t player,bool local,uint32_t stats) {
  const float tackle=TakeTacklePaid(base,player);   // (always taken: it belongs to this window)
  const auto marked=Read(base,player+kMpMarked);
  if(!local || !stats || !(marked&kMarkedFlag)) return {};
  const float drop=Float(base,player+kMpMark)-Float(base,stats+8)-tackle;
  return drop>=kMinThrow && drop<=1000 ? Throw{drop,marked&0xFFFF,(marked&kMarkedSerpent)!=0} : Throw{};
}
// Half of an MP cost back, as Dana's (cost+1)/2 charge. The +.25 keeps a
// cost read a little short (regeneration in the same window) at its half.
static float HalfRefund(float spent) {return std::floor(spent/2+.25f);}
static void RefundBetweenUpdates(uint8_t* base,uint32_t player,uint32_t stats,const Throw& t) {
  if(t.spent>=kMinThrow && ActivePluto(base,player,5)) Float(base,stats+8,Float(base,stats+8)+HalfRefund(t.spent));
}
static void MarkMp(uint8_t* base,uint32_t player,bool local,uint32_t stats,uint32_t held) {
  if(local && stats) {
    Float(base,player+kMpMark,Float(base,stats+8));
    Write(base,player+kMpMarked,kMarkedFlag|(ActivePluto(base,player,1)?kMarkedSerpent:0)|(held&0xFFFF));
  }
  else Write(base,player+kMpMarked,0);
}

REX_EXTERN(sub_836D1FC8) {
  const auto player=ctx.r3.u32, stats=Read(base,player+88);
  // The local Nathan reads its buttons, pays and announces; a copy of another
  // machine's Nathan replays what that machine announced (ReplayScope: no MP,
  // no self-heal; no save access at all).
  const bool local=LocalPlayer(base,player);
  const ReplayScope replay(base,player,!local);
  const Throw between=SpentBetweenUpdates(base,player,local,stats);
  RefundBetweenUpdates(base,player,stats,between);
  if(local) {PPCContext grant=ctx;GrantTackle(grant,base,player);}
  const auto standing=Read(base,player+0x60);
  const auto input=local && standing ? Read(base,standing+12) : 0;
  uint32_t held=input ? Read(base,input) : 0;
  uint32_t pressed=input ? Read(base,input+4) : 0;
  const float frame_dt=Float(base,player+564);
  auto s=Load(base,player);
  const bool was_enabled=s.enabled;
  const auto previous_action=s.action,previous_attribute=s.attribute;
  const bool was_casting=s.cast_remaining>0;
  if(!local) {
    const auto net=ReceiveEvents(ctx,base,player);held=net.held;pressed=net.pressed;
    s=Load(base,player);
  }
  bool swapping=false;
  if(local) swapping=CardSwapInput(ctx,base,player,held);
  else {Write(base,player+kSwapHeld,0);Write(base,player+kSwapDirections,0);}
  s.Select(Attribute(base,player),Action(base,player));
  const auto state=Read(base,player+572);
  const bool summon_state=s.action!=kActionUranus || (state>=1 && state<=16);
  const bool direct_edge=local && !swapping && (held&kRb) && !s.previous_rb;
  // A copy's MP is its owner's business: it only turns off when told to.
  s.Frame(local && !swapping && (held&kRb)!=0,Paired(base,player) && summon_state,Alive(base,player),
          local ? (stats ? Float(base,stats+8) : 0) : 1e9f,WhipState(base,player),frame_dt);
  if (local && stats && s.enabled && TimedAction(s.action)) {
    float mp=Float(base,stats+8);
    s.DrainMana(mp,frame_dt);
    Float(base,stats+8,mp);
  }
  if(s.Direct() && direct_edge && Paired(base,player) && Alive(base,player) && !WhipState(base,player) && state>=1 && state<=16 && DirectCast(ctx,base,player,s))
    Announce(ctx,base,player,NetId(kNetCast,s.action,s.attribute));
  const auto motion=Read(base,player+584);
  if (s.Fire() && (motion==191 || motion==192)) {
    s.hold_time+=frame_dt>0 && frame_dt<=.1f ? frame_dt : 1.0f/60;
  } else if(s.action==kActionSaturn && Read(base,player+584)>=191 && WhipState(base,player))s.hold_time+=frame_dt;else s.hold_time=0;
  const bool summon=s.action==kActionUranus && s.enabled;
  const bool casting=s.cast_remaining>0 && (summon || (state>=1 && state<=9));
  const bool started=s.enabled && (!was_enabled || previous_action!=s.action || previous_attribute!=s.attribute);
  if (started && summon && stats) {
    if(local) Float(base,stats+8,std::fmax(0.0f,Float(base,stats+8)-s.Cost()));
    BeginSummon(ctx,base,player,s);
  }
  if (summon) UpdateSummon(ctx,base,player,s);
  const bool thrown=false; // direct casts consume RB only
  if (!swapping) SaturnShot(ctx,base,player,s,pressed,frame_dt);
  Save(base,player,s); Animations(base,s);
  if (started) Sound(ctx,base,player,summon ? 349 : 300);
  if (was_casting!=(s.cast_remaining>0) && state>=1 && state<=9) {
    // Switch only on cast entry/exit; palette pulses never restart clips.
    // The inherited motion setter uses these same two byte flags.
    base[player+7]=1; base[player+8]=1;
  }
  // RB belongs to DSS on Nathan; suppress any inherited personal-skill action.
  if (input) {
    const auto consumed=kRb|kY|(swapping ? kDirections : 0)|(thrown ? kAttackButton : 0);
    auto native_held=casting?0:held&~consumed,native_pressed=casting?0:pressed&~consumed;
    if(!swapping)AdjustDssInput(base,player,s,held,native_held,native_pressed,frame_dt);
    Write(base,input,native_held);Write(base,input+4,native_pressed);
  }
  // Levitation uses dedicated ROM frames. Keep the native update running
  // for damage, status timers and recovery, while anchoring the cast position.
  const float subweapon_mp=stats?Float(base,stats+8):0;
  // X5 (port): Pluto + Manticore halves sub-weapon costs. Dana gave the native
  // update a discounted copy of the 70-byte row from an exe hook on every
  // table lookup (8246D8E8); here the MP the native update spent is refunded by
  // half, (cost+1)/2 kept as his rounding. A throw needs the full cost in MP.
  const bool half_cost=local && stats && ActivePluto(base,player,5);
  __imp__sub_836D1FC8(ctx,base);
  const float tackle=TakeTacklePaid(base,player);
  const float spent=stats ? subweapon_mp-Float(base,stats+8)-tackle : 0;   // (this update's throw, not its Tackle)
  if(half_cost && spent>=kMinThrow && spent<=1000) Float(base,stats+8,Float(base,stats+8)+HalfRefund(spent));
  if(local) {
    // a throw inside the native update (this frame's buttons and pair, not
    // while they swap cards), else one made after the last update (the buttons
    // and pair marked with it, whatever this frame's are)
    const bool inside=!swapping && spent>=kMinThrow && spent<=1000;
    const auto family=inside ? AdditionalSubweapon(ctx,base,player,held,ActivePluto(base,player,1))
                     : between.spent>=kMinThrow ? AdditionalSubweapon(ctx,base,player,between.held,between.serpent && Alive(base,player)) : 7;
    if(family<7) Announce(ctx,base,player,NetId(kNetSubweapon,0,0,family));
  }
  if (summon && Alive(base,player)) AnchorSummon(base,player);
  ProgressFrame(ctx,base,player,held);
  RefreshWhip(base,player);
  AllDssFrame(ctx,base,player,Load(base,player),swapping?0:held,swapping?0:pressed,frame_dt);
  UpdateProjectiles(ctx,base,player,Load(base,player),frame_dt);
  FrameSounds(ctx,base,player);
  if (input) {
    Write(base,input,held); Write(base,input+4,pressed);
  }
  if(local) AnnounceFrame(ctx,base,player,swapping?0:held,frame_dt);
  MarkMp(base,player,local,stats,held);
}

REX_EXTERN(sub_836DBEF8) {
  const auto state=ctx.r3.u32, motion=ctx.r4.u32;
  const auto player=Read(base,state+4);
  // A copy's swings arrive as its owner's Swing events (ReceiveEvents).
  if (player && motion>=187 && motion<=190 && LocalPlayer(base,player)) {
    const bool big=RecordDssSwing(base,player);
    auto s=Load(base,player);
    s.Select(Attribute(base,player),Action(base,player));
    const auto stats=Read(base,player+88);
    float mp=stats ? Float(base,stats+8) : 0;
    bool paid=false;
    if ((s.action!=kActionDiana || ProjectileRoom(base,player)) && s.Swing(Paired(base,player),Alive(base,player),mp)) {
      paid=true;
      Float(base,stats+8,mp);
      SwingProjectile(ctx,base,player,s);
      if (s.action==kActionMercury && s.attribute==8) { // Mercury + Unicorn restores 1% max HP per paid swing.
        const float maxhp=Float(base,stats+16)+Float(base,stats+28);
        SummonHeal(ctx,base,player,std::fmax(1.0f,std::floor(maxhp/100)));
      }
    }
    Save(base,player,s); Animations(base,s);
    SwingSound(ctx,base,player);
    if(s.enabled && s.attribute<10) Announce(ctx,base,player,NetId(kNetSwing,s.action,s.attribute,(paid?1:0)|(big?2:0)));
  }
  // Motions 191/192 are held rotations: no per-frame/per-hit mana charge.
  __imp__sub_836DBEF8(ctx,base);
}

// The only two native readers of the boots speed fields. D7C50 reaches C9A0
// through its own update, so the scope must stay safe when nested.
REX_EXTERN(sub_836DC9A0) {
  const DssSpeedScope speed(base,ctx.r3.u32);
  __imp__sub_836DC9A0(ctx,base);
}
REX_EXTERN(sub_836D7C50) {
  const DssSpeedScope speed(base,ctx.r3.u32);
  __imp__sub_836D7C50(ctx,base);
}

REX_EXTERN(sub_836D3670) {
  const auto player=ctx.r3.u32;
  __imp__sub_836D3670(ctx,base); // STR, including the original game's buffs
  const auto s=Load(base,player);
  if ((s.action==kActionMercury || s.action==kActionVenus) && ActiveDss(base,player,s) && Alive(base,player)) {
    // Venus STR is a stat boost (bonus part grows); the Mercury whip is
    // combo damage (whole multiplier grows with the pair level).
    ctx.f1.f64=s.action==kActionVenus
      ? std::floor(ctx.f1.f64*PairPercent(base,player,kVenusStrength[s.attribute])/100.0)
      : double(float(ctx.f1.f64*s.Strength()*PairDamage(base,player)));
  }
}

REX_EXTERN(sub_836D36B8) {
  const auto player=ctx.r3.u32;
  __imp__sub_836D36B8(ctx,base); // INT with equipment and native buffs
  const auto s=Load(base,player);
  if (ActiveVenus(base,player,s) && s.attribute==6) ctx.f1.f64=std::floor(ctx.f1.f64*PairBonus(base,player,1.25f));
}

REX_EXTERN(sub_836D3790) {
  const auto player=ctx.r3.u32;
  __imp__sub_836D3790(ctx,base); // LCK feeds the normal item-drop calculation
  const auto s=Load(base,player);
  if (ActiveVenus(base,player,s) && s.attribute==2) ctx.f1.f64=std::floor(ctx.f1.f64*PairBonus(base,player,1.25f));
}


// Bank paths live in Nathan's allocated player extension. Guest module data
// is read-only; the loader can retain either path safely for async loading.
REX_EXTERN(sub_836D1358) {
  ctx.r3.u64=ctx.r3.u32+(ctx.r4.u8 ? 984 : 952);
}
// Damage/death voice events are emitted once from the actual HP transition.
// Suppress the inherited Simon voice callback to avoid a second character.
REX_EXTERN(sub_836D1378) { ctx.r3.u64=0; }

// ---- X1: the colliders' methods (module stubs, see kStubPrepare)
// Prepare (+0x1C on particles and contact hits): Dana's PrepareSummonParticle.
namespace {
void NativeMethod(PPCContext& ctx,uint8_t* base,uint32_t function) {rex::runtime::ResolveIndirectFunction(function)(ctx,base);}
void SubmitArea(PPCContext& ctx,uint8_t* base,uint32_t hit) {
  PPCContext area=ctx;area.r3.u64=hit;area.r4.u64=hit+0x1A0;
  rex::runtime::ResolveIndirectFunction(0x82484180)(area,base);
}
bool PrepareSummonParticle(PPCContext& ctx,uint8_t* base) {
  const auto hit=ctx.r3.u32;
  if(!SummonCollider(base,hit))return false;
  const auto tag=Read(base,hit+0x190);
  if(tag!=kSummonParticleTag && tag!=kSummonContactTag)return false;
  const auto owner=Entity(base,Read(base,hit+0xA4)),player=PlayerComponent(base,owner);
  if(!player || Read(base,player)!=kVtable || Read(base,hit+0x198)!=Read(base,player+1308)) {base[hit+0x17]=1;return true;}
  const auto s=Load(base,player);
  if(!Summoning(base,player,s)){base[hit+0x17]=1;return true;}
  if(tag==kSummonParticleTag) {
    const auto p=FindSummonParticle(s,Read(base,hit+0x184));
    if(!p){base[hit+0x17]=1;return true;}
    const int cx=(p->left+p->right)/2,cy=(p->top+p->bottom)/2;
    Float(base,hit+0x2C,Float(base,player+1280)+cx);Float(base,hit+0x30,Float(base,player+1284)+cy);
    Write(base,hit+0x1A0,p->left-cx);Write(base,hit+0x1A4,p->top-cy);Write(base,hit+0x1A8,p->right-cx);Write(base,hit+0x1AC,p->bottom-cy);
  } else {
    const auto slot=Read(base,hit+0x184);if(slot>=kSummonContactCount){base[hit+0x17]=1;return true;}
    const auto at=player+kSummonContacts+slot*kSummonContactBytes;
    const auto pose=ContactPose(s.pulse_time-Float(base,at+12));
    if(!Read(base,at) || Float(base,at+12)!=Float(base,hit+0x19C) || pose>=7){base[hit+0x17]=1;return true;}
    const float x=Float(base,at+4),y=Float(base,at+8);
    const float dx=x-Float(base,player+1280),dy=y-Float(base,player+1284);
    if(dx < -160 || dx>160 || dy < -180 || dy>12){base[hit+0x17]=1;return true;}
    Float(base,hit+0x2C,x);Float(base,hit+0x30,y);
    const auto& b=kBlackDogAuraBounds[pose];
    Write(base,hit+0x1A0,std::max(b[0],int(std::ceil(-160-dx))));Write(base,hit+0x1A4,std::max(b[1]-1,int(std::ceil(-181-dy))));
    Write(base,hit+0x1A8,std::min(b[2],int(std::floor(160-dx))));Write(base,hit+0x1AC,std::min(b[3]-1,int(std::floor(11-dy))));
  }
  SubmitArea(ctx,base,hit);Write(base,hit+0x18C,1);
  return true;
}
// Attack (+0x24 on particles and contact hits, +0x1C on the others): Dana's
// ColliderAttack, unchanged but for the calls (the exe through the dispatcher).
void ColliderAttack(PPCContext& ctx,uint8_t* base) {
  const auto hit=ctx.r3.u32;
  if(!SummonCollider(base,hit)) {NativeMethod(ctx,base,kNativeAttack);return;}
  const auto owner=Entity(base,Read(base,hit+0xA4));
  const auto player=PlayerComponent(base,owner);
  const bool pooled=Read(base,hit+0x190)==kProjTag;
  const bool tackle=Read(base,hit+0x190)==kTackleTag;
  const bool particle=Read(base,hit+0x190)==kSummonParticleTag;
  if(!player || Read(base,player)!=kVtable) {base[hit+0x17]=1;return;}
  if(tackle) {
    // The tackle's single attack area lives exactly as long as the dash and
    // stays ahead of Nathan, re-submitted every frame like the whip's own hit
    // object, so the collision manager treats it as one attack.
    if(!Alive(base,player) || !TackleDashing(base,player,Read(base,hit+0x184))) {base[hit+0x17]=1;return;}
    Float(base,hit+0x2C,Float(base,owner+0x8D4)+Float(base,player+kTackle+8)*kTackleAhead);
    Float(base,hit+0x30,Float(base,owner+0x8D8)-24);
    Write(base,hit+0x18C,0);
    Float(base,hit+0x188,0);
  } else if(!(pooled ? Alive(base,player) : Summoning(base,player,Load(base,player)))) {base[hit+0x17]=1;return;}
  const bool contact=Read(base,hit+0x190)==kSummonContactTag;
  if((particle || contact) && (Read(base,hit+0x198)!=Read(base,player+1308) || base[hit+0x17]))return;
  const auto slot=Read(base,hit+0x194);
  if(pooled && slot<kProjCount) {
    const auto p=LoadProjectile(base,ProjAddress(player,slot));
    if(p.kind==kProjNone || p.kind==kProjPuff || p.kind==kProjFamiliar || (p.flags>>16)!=Read(base,hit+0x184)) {base[hit+0x17]=1;return;}
  }
  float dt=float(ctx.f1.f64);if(!(dt>0 && dt<=.1f)) dt=1.0f/60;
  const float age=Float(base,hit+0x188)+dt;Float(base,hit+0x188,age);
  if(!(particle || contact) && age>.12f) {base[hit+0x17]=1;return;}
  // Submit once, through HoD's normal collision manager; enemy resistance,
  // status immunity, damage feedback, kill credit and drops remain native.
  const auto prepared=Read(base,hit+0x18C);
  if((particle || contact) ? prepared==1 : !prepared) {
    Write(base,hit+0x18C,(particle || contact)?2:1);
    if(!(particle || contact)) SubmitArea(ctx,base,hit);
    const auto request=Read(base,hit+0xAC);
    if(request!=0xFFFFFFFFu) {
      // A submitted rectangle is only a collision request. Native actors then
      // explicitly resolve that request against enemy/other-player volumes.
      uint32_t mask=0x40000000u;
      const auto flags=Read(base,hit+0xB0);
      if(flags&0x80000000u) {
        const auto game=NativeQuery(ctx,base,0x82223348,0);
        mask=game && Read(base,game+0xFB8)==2 ? 15 : 12;
      } else if(flags&0x40000000u) mask=3;
      std::memset(base+hit+0x1C0,0,16);
      PPCContext resolve=ctx;resolve.r3.u64=hit+0x1C0;resolve.r4.u64=request;resolve.r5.u64=mask;
      rex::runtime::ResolveIndirectFunction(0x823C4E00)(resolve,base);
      Write(base,player+1300,Read(base,player+1300)+1);
      // Ask the game directly whether a shot landed: bit 0x40000000 makes
      // 823C4E00 report the first overlapping volume without running any
      // callbacks; 0x20 selects neutral hurt volumes and 2 opposing players'.
      if(pooled && slot<kProjCount) {
        std::memset(base+hit+0x1D0,0,16);
        PPCContext probe=ctx;probe.r3.u64=hit+0x1D0;probe.r4.u64=request;probe.r5.u64=0x40000000u|0x20u|2u;
        rex::runtime::ResolveIndirectFunction(0x823C4E00)(probe,base);
        const auto struck=Read(base,hit+0x1D0);
        if(probe.r3.u32 && struck && IsHurtRecord(Read(base,struck+4))) {
          MarkProjectileHit(base,player,slot,Read(base,hit+0x184),Read(base,struck+0x14));
          Write(base,player+1304,Read(base,player+1304)+1);
        }
      }
    }
  }
}
}
REX_EXTERN(sub_836EC160) {   // kStubPrepare
  if(PrepareSummonParticle(ctx,base)) return;
  NativeMethod(ctx,base,kNativePrepare);
}
REX_EXTERN(sub_836EC170) {   // kStubAttack
  ColliderAttack(ctx,base);
}
