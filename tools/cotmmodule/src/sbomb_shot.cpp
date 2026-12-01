// Skeleton Bomber's bombs and explosions (M9 of docs/research/CATACOMBS_PORT.md 2.3): the shot module dllshotSBomb =
// Legion's falling body (dllshotRegionHuman) cloned to slot 0x87E00000, shot ID 0x4007, sprite p_SBombs.opd
// (hodlib/moduleclone.py, cotm_bomber_art). From Dana's skeleton_bomber_shot_module.cpp (his dllshotCm007 at
// 0x85980000: every module address here is his + 0x01E80000). The same puppets as Cerberus's projectiles: the bomber
// (sbomb_module.cpp) runs CotM's bomb and writes each shot's position and animation into its table every frame
// (cotm_puppet_shot.h).
#include COTM_MODULE_HEADER
#include "cotm_puppet_shot.h"

REX_EXTERN(__imp__sub_87E11AB8);
REX_EXTERN(__imp__sub_87E11D40);

namespace sbomb_shot {
namespace {
constexpr uint32_t kBase = 0x87E00000;   // the module's slot (moduleclone.MODULES["dllshotSBomb"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotSBomb's code names its own addresses for its slot");
#endif
cotm::Lock g_lock;
cotm_puppet::State* g_state = nullptr;
}  // namespace
}  // namespace sbomb_shot

// Setup (slot 4): a puppet takes its row; anything else stays Legion's body.
REX_EXTERN(sub_87E11AB8) {
  __imp__sub_87E11AB8(ctx, base);
  if (cotm::ExeOk(base, "bomber-shot")) cotm_puppet::Setup(ctx, base, sbomb_shot::g_lock, sbomb_shot::g_state);
}

// Update (slot 9): follow the row; a removed row ends the shot.
REX_EXTERN(sub_87E11D40) {
  if (!cotm::ExeOk(base, "bomber-shot")) { __imp__sub_87E11D40(ctx, base); return; }
  cotm_puppet::Update(ctx, base, sbomb_shot::g_lock, sbomb_shot::g_state,
                      [](PPCContext& c, uint8_t* b) { __imp__sub_87E11D40(c, b); });
}
