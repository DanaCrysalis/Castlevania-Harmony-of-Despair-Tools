// Soma's Cerberus soul (soul 117; M6 of docs/research/CATACOMBS_PORT.md 2.3): the module dllshotSoulCerbs (the R.
// Zombie soul's code, cloned to slot 0x87B00000 by hodlib/moduleclone.py). From Dana's cerberus_soul_module.cpp (his
// dllshotSoulCm068 at 0x85880000: every module address here is his + 0x02280000). The behaviour is shared:
// cotm_orb_spell.h.
#include COTM_MODULE_HEADER
#include "cotm_orb_spell.h"

REX_EXTERN(__imp__sub_87B11D38);

namespace cerbs_soul {
namespace {
constexpr uint32_t kBase = 0x87B00000;   // the module's slot (moduleclone.MODULES["dllshotSoulCerbs"])
#ifndef COTM_HARNESS
static_assert(REX_IMAGE_BASE == kBase, "dllshotSoulCerbs's code names its own addresses for its slot");
#endif
constexpr cotm_orb::Module kModule{0, 117, "cerb-soul"};
}  // namespace
}  // namespace cerbs_soul

// Per-frame update (vtable slot 9; the template's 0x84211D38).
REX_EXTERN(sub_87B11D38) {
  if (!cotm::ExeOk(base, "cerb-soul")) { __imp__sub_87B11D38(ctx, base); return; }
  cotm_orb::Update(ctx, base, cerbs_soul::kModule, [](PPCContext& c, uint8_t* b) { __imp__sub_87B11D38(c, b); });
}
