// Charlotte's Lightning Orb (learningset 26; M7 of docs/research/CATACOMBS_PORT.md 2.3): the module dllshotLearnCerbs
// (the R. Zombie soul's code, cloned to slot 0x87C00000 by hodlib/moduleclone.py). From Dana's
// cerberus_spell_module.cpp (his dllshotLearnCm068 at 0x85900000: every module address here is his + 0x02300000).
// The behaviour is shared: cotm_orb_spell.h. Cerberus's own orbs and bolts are shots of this module too.
#include COTM_MODULE_HEADER
#include "cotm_orb_spell.h"

REX_EXTERN(__imp__sub_87C11D38);

namespace cerbs_spell {
namespace {
constexpr uint32_t kBase = 0x87C00000;   // the module's slot (moduleclone.MODULES["dllshotLearnCerbs"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotLearnCerbs's code names its own addresses for its slot");
#endif
constexpr cotm_orb::Module kModule{8, 26, "cerb-spell"};
}  // namespace
}  // namespace cerbs_spell

// Per-frame update (vtable slot 9; the template's 0x84211D38).
REX_EXTERN(sub_87C11D38) {
  if (!cotm::ExeOk(base, "cerb-spell")) { __imp__sub_87C11D38(ctx, base); return; }
  cotm_orb::Update(ctx, base, cerbs_spell::kModule, [](PPCContext& c, uint8_t* b) { __imp__sub_87C11D38(c, b); });
}
