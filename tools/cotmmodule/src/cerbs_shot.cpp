// Cerberus's projectiles (M5 of docs/research/CATACOMBS_PORT.md 2.3): the shot module dllshotCerbs = Legion's falling
// body (dllshotRegionHuman) cloned to slot 0x87A00000, shot ID 0x4068, sprite p_Cerbss.opd (hodlib/moduleclone.py,
// cotm_cerberus_art). From Dana's cerberus_shot_module.cpp (his dllshotCm068 at 0x85800000: every module address here
// is his + 0x02200000). Every shot is a puppet of the boss (cerbs_module.cpp): cotm_puppet_shot.h. The orbs and bolts
// are not these puppets: Cerberus fires them as Lightning Orb shots (dllshotLearnCerbs, cotm_orb_spell.h).
#include COTM_MODULE_HEADER
#include "cotm_puppet_shot.h"

REX_EXTERN(__imp__sub_87A11AB8);
REX_EXTERN(__imp__sub_87A11D40);

namespace cerbs_shot {
namespace {
constexpr uint32_t kBase = 0x87A00000;   // the module's slot (moduleclone.MODULES["dllshotCerbs"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotCerbs's code names its own addresses for its slot");
#endif
cotm::Lock g_lock;
cotm_puppet::State* g_state = nullptr;
}  // namespace
}  // namespace cerbs_shot

// Setup (slot 4): a puppet takes its row; anything else stays Legion's body.
REX_EXTERN(sub_87A11AB8) {
  __imp__sub_87A11AB8(ctx, base);
  if (cotm::ExeOk(base, "cerb-shot")) cotm_puppet::Setup(ctx, base, cerbs_shot::g_lock, cerbs_shot::g_state);
}

// Update (slot 9): follow the row; a removed row ends the shot.
REX_EXTERN(sub_87A11D40) {
  if (!cotm::ExeOk(base, "cerb-shot")) { __imp__sub_87A11D40(ctx, base); return; }
  cotm_puppet::Update(ctx, base, cerbs_shot::g_lock, cerbs_shot::g_state,
                      [](PPCContext& c, uint8_t* b) { __imp__sub_87A11D40(c, b); });
}
