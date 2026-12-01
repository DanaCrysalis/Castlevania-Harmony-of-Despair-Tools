"""The CotM enemy modules' own code (the Catacombs port, docs/research/CATACOMBS_PORT.md 2.3-2.6, 4.2; steps C3-C6).

Dana's 26 overrides (CVHDmods mods/catacombs/src, read only) ported into src/, and one of the port's own (Cerberus's
factory, so a later Cerberus at the same address gets its preloads: PORT_OVERRIDES): one source per module, compiled into the
module's host library harmonyrecomp_<name>.dll by hodlib/enemymodule.build as its extra source, over the module's
generated functions (hodlib/moduleclone.build_module(profile, name, xex, out_dir, extra=extra(name))).

  module              source            overrides (our address <- Dana's)
  DLL_PWorm           pworm_module.cpp  factory, slot 1, setup, update
  dllshotPWorm        pworm_shot.cpp    setup, update
  dllshotSoulPWorm    pworm_soul.cpp    update
  DLL_Cerbs           cerbs_module.cpp  factory (the port's), slot 1, bank name (slot 103), setup, draw setup, hit,
                                        death, update
  dllshotCerbs        cerbs_shot.cpp    setup, update           (cotm_puppet_shot.h)
  dllshotSoulCerbs    cerbs_soul.cpp    update                  (cotm_orb_spell.h)
  dllshotLearnCerbs   cerbs_spell.cpp   update                  (cotm_orb_spell.h)
  DLL_SBomb           sbomb_module.cpp  factory, slot 1, setup, update
  dllshotSBomb        sbomb_shot.cpp    setup, update           (cotm_puppet_shot.h)
  dllshotSoulSBomb    sbomb_soul.cpp    update, slot 16 "end now" (cotm_orb_spell.h's helpers)

Addresses: every module address of Dana's moves into our clone slot by moduleclone.from_dana (his base -> our slot);
the sources name the moved ones (sub_<ours>, kBase + offset, with a static_assert against the generated header's
REX_IMAGE_BASE). Exe addresses stay as they are and are checked once at run time (cotm_common.h kExeWords: on a
mismatch every override runs the template's own function). The port's changes to Dana's code are listed at the top of
each source and in cotm_common.h.

The sources include only the module's generated header (COTM_MODULE_HEADER, the header define) and src/: nothing is
generated here, nothing is read next to the exe.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
HEADER_DEFINE = "COTM_MODULE_HEADER"
HEADERS = ("cotm_common.h", "cotm_orb_spell.h", "cotm_puppet_shot.h")

# Each module: its source and Dana's overrides [(Dana's address, what)], in the order of his source.
MODULES = {
    "DLL_PWorm": ("pworm_module.cpp", (
        (0x893913F0, "M1: the factory (export 1): remembers new objects for their shot preload"),
        (0x893917E0, "M1: slot 1 (the Bat's shared empty function): the small-worm shot's preload request"),
        (0x893915A0, "M1: spawn setup (slot 2): poison on contact"),
        (0x893917E8, "M1: per-frame update (slot 7): hang, creep, release small worms, CotM death"))),
    "dllshotPWorm": ("pworm_shot.cpp", (
        (0x85791AB8, "M2: setup (slot 4): crawl speed; chunk and explosion debris"),
        (0x85791D40, "M2: update (slot 9): lifetime, wall turns, debris flight"))),
    "dllshotSoulPWorm": ("pworm_soul.cpp", (
        (0x85711D38, "M3: update (slot 9): thrown from the hand, a worm's crawl"),)),
    "DLL_Cerbs": ("cerbs_module.cpp", (
        (0x8BF11488, "M4: the factory (export 1, the port's own): remembers new objects for their preloads"),
        (0x8BF11A18, "M4: slot 1: Cerberus's and the Lightning Orb's shot preloads"),
        (0x8BF13F90, "M4: slot 103 (patched): the voice bank's name VX_ENEMY_CERBERUS"),
        (0x8BF11B08, "M4: setup (slot 2)"),
        (0x8BF12090, "M4: draw setup (slot 3): Legion's corpse layers off"),
        (0x8BF13798, "M4: hit callback (slot 31): wakes Cerberus"),
        (0x8BF13810, "M4: death callback (slot 32): Legion's core death"),
        (0x8BF12548, "M4: per-frame update (slot 7): CotM's Cerberus"))),
    "dllshotCerbs": ("cerbs_shot.cpp", (
        (0x85811AB8, "M5: setup (slot 4): a puppet takes its row"),
        (0x85811D40, "M5: update (slot 9): follow the row"))),
    "dllshotSoulCerbs": ("cerbs_soul.cpp", (
        (0x85891D38, "M6: update (slot 9): the lightning orb (soul 117)"),)),
    "dllshotLearnCerbs": ("cerbs_spell.cpp", (
        (0x85911D38, "M7: update (slot 9): the Lightning Orb (learningset 26), Cerberus's orbs and bolts"),)),
    "DLL_SBomb": ("sbomb_module.cpp", (
        (0x894113F0, "M8: the factory (export 1)"),
        (0x894117E0, "M8: slot 1: the bomb shot's preload request"),
        (0x894115A0, "M8: spawn setup (slot 2): a floor walker"),
        (0x894117E8, "M8: per-frame update (slot 7): walk, throw, CotM death"))),
    "dllshotSBomb": ("sbomb_shot.cpp", (
        (0x85991AB8, "M9: setup (slot 4): a puppet takes its row"),
        (0x85991D40, "M9: update (slot 9): follow the row"))),
    "dllshotSoulSBomb": ("sbomb_soul.cpp", (
        (0x85A11D38, "M10: update (slot 9): the thrown bomb (soul 118)"),
        (0x85A12038, "M10: slot 16 (end now): a flying bomb explodes instead"))),
}


# The port's own overrides (not in Dana's source), by the address in his module's space, as the rest of MODULES: Legion's
# factory, which Dana's Cerberus did not hook (his slot 1 kept a set of addresses it had preloaded, never cleared).
PORT_OVERRIDES = {"DLL_Cerbs": (0x8BF11488,)}


class CotmModuleError(ValueError):
    pass


def _moduleclone():
    try:
        from hodlib import moduleclone
    except ImportError:   # (tools/ on sys.path, as for every hodlib user)
        sys.path.insert(0, os.path.dirname(HERE))
        from hodlib import moduleclone
    return moduleclone


def source(name):
    """The module's own source (absolute path)."""
    if name not in MODULES:
        raise CotmModuleError("no CotM module %r (one of %s)" % (name, ", ".join(MODULES)))
    return os.path.join(SRC, MODULES[name][0])


def overrides(name):
    """[(our address, Dana's address, what)] of the module's overrides: Dana's moved into its clone slot."""
    source(name)
    mc = _moduleclone()
    return [(mc.from_dana(name, a), a, what) for a, what in MODULES[name][1]]


def extra(name):
    """hodlib/enemymodule.build's `extra` (through moduleclone.build_module) for the module `name`: its source, src/ for
    the shared headers, the header define and the overridden functions (each must be generated by codegen: they are
    reached only through the module's vtable and export table)."""
    src = source(name)
    missing = [h for h in HEADERS if not os.path.isfile(os.path.join(SRC, h))] + (
        [] if os.path.isfile(src) else [os.path.basename(src)])
    if missing:
        raise CotmModuleError("the CotM module sources lack %s: reinstall the tools" % ", ".join(missing))
    return {"sources": [src], "includes": [SRC], "header_define": HEADER_DEFINE,
            "functions": [(a, what) for a, _d, what in overrides(name)]}


def count():
    """The number of overrides (Dana's 26 and the port's PORT_OVERRIDES: 27)."""
    return sum(len(v[1]) for v in MODULES.values())
