"""Test fixture: the four compiled hub features the HoD proxy retired in K7 (refectio, arma-custos, shield-rod, familiars: the
built-in Glyphs, Shield Rod and Familiars mods run as behaviour scripts now). The loader no longer knows them, but the generic
hub-feature checks the tests still make (settings ranges, paired settings, data files, art layouts, the hub's text and merge
rules) are easiest to keep on these four, so install() puts them back into hodlib.hodmod for a test run only. Never imported by
the tools.

  from hodlib import hubfixture; hubfixture.install()
"""
from hodlib import hodmod

RETIRED_SETTINGS = {
    # (the art keys, agreed with the HoD proxy session 2026-11-23, all optional, the proxy using Dana's values for any
    # left out: the frame layout of data/opd/skill/rfx/p_rfx00.opd and acx/p_acx00.opd, which the art recipes check
    # against these numbers (_glyph_layouts), and how the effect is drawn. No p_*.opd: the proxy draws nothing)
    "refectio": {"glyph_index": (0, 255, True, True), "ticks": (1, 600, True, True),
                 "tick_seconds": (0.05, 60, False, True),
                 "ring_frames": (1, 64, True, False), "ring_a0": (0, 255, True, False), "ring_b0": (0, 255, True, False),
                 "wisp_frames": (1, 64, True, False), "fleck0": (0, 255, True, False), "fleck_frames": (1, 64, True, False),
                 "smoke_band0": (0, 255, True, False), "smoke_bands": (1, 16, True, False),
                 "ring_step_frames": (0.25, 60, False, False), "wisp_step_frames": (0.25, 60, False, False),
                 "ring_b_delay_frames": (0, 120, False, False), "wisp_every_frames": (0.25, 60, False, False),
                 "ring_offset_y": (-256, 256, False, False), "wisp_offset_y": (-256, 256, False, False),
                 "wisp_spread_x": (0, 128, False, False), "wisp_spread_y": (0, 128, False, False),
                 "wisp_rise_min": (0, 32, False, False), "wisp_rise_max": (0, 32, False, False),
                 "wisp_drift": (0, 16, False, False)},
    "arma-custos": {"glyph_index": (0, 255, True, True), "seconds": (1, 3600, False, True),
                    "str_level1": (0, 999, False, True), "str_max": (0, 999, False, True),
                    "missing_hp_bonus": (0, 10, False, False), "custos_pair_multiplier": (0, 10, False, False),
                    "custos_item_a": (0, 65535, True, False), "custos_item_b": (0, 65535, True, False),
                    "mastery_every_seconds": (0.1, 600, False, False),
                    "ring_frames": (1, 64, True, False), "ring_a0": (0, 255, True, False), "ring_b0": (0, 255, True, False),
                    "head0": (0, 255, True, False), "ring_step": (0.25, 60, False, False),
                    "ring_b_delay": (0, 120, False, False), "head_step": (0.25, 60, False, False),
                    "head_offset_x": (-256, 256, False, False), "head_offset_y": (-256, 256, False, False),
                    "head_opacity": (0, 1, False, False),
                    **{"head_loop_%d" % i: (0, 15, True, False) for i in range(12)}},
    # (tools/hodproxy/shieldrod.h: the rod's item id and global weapon index, where the mod appended its row; the rest
    # optional, the proxy using Dana's values for any left out)
    "shield-rod": {"rod_item": (1, 65535, True, True), "rod_weapon": (1, 65535, True, True),
                   "rod_attack_with_shield": (0, 999, False, False), "buff_frames": (60, 100000, True, False),
                   "buff_amount": (0, 999, False, False), "share_x": (0, 10000, False, False),
                   "share_y": (0, 10000, False, False), "leech_hp": (0, 999, False, False),
                   "leech_mp": (0, 999, False, False), "leech_invulnerable": (0, 10000, True, False),
                   "leech_drain_every": (1, 10000, True, False), "leech_power": (0, 9999, False, False)},
    # (tools/hodproxy/familiars.h kKeys/kRanges, as sotn_familiars.SETTINGS lists them: the five cards' item ids, where
    # the mod appended their soul rows, required; the rest optional, the proxy using Dana's values for any left out)
    "familiars": {"ghost_item": (1, 65535, True, True), "bat_item": (1, 65535, True, True),
                  "faerie_item": (1, 65535, True, True), "demon_item": (1, 65535, True, True),
                  "sword_item": (1, 65535, True, True), "max_copies": (1, 99, True, False),
                  "search_x": (1, 5000, False, False), "search_y": (1, 5000, False, False),
                  "ghost_power_l1": (0, 9999, False, False), "ghost_power_max": (0, 9999, False, False),
                  "ghost_steal_from": (0, 98, True, False), "ghost_steal_max": (0, 999, False, False),
                  "ghost_delay_scale": (0.05, 10, False, False), "ghost_min_delay": (1, 10000, True, False),
                  "ghost_approach_divisor": (1, 1000, False, False), "ghost_approach_max": (0.1, 100, False, False),
                  "ghost_cling_share": (0.01, 1, False, False), "ghost_cling_catch_up": (0.1, 100, False, False),
                  "ghost_cling_hold": (0, 1000, False, False), "ghost_cling_release": (0, 1000, False, False),
                  "ghost_lost_grace": (0, 10000, True, False), "ghost_face_dead_zone": (0, 100, False, False),
                  "bat_power_l1": (0, 9999, False, False), "bat_power_max": (0, 9999, False, False),
                  "bat_cooldown": (1, 10000, True, False), "demon_power_l1": (0, 9999, False, False),
                  "demon_power_max": (0, 9999, False, False), "demon_cooldown": (1, 10000, True, False),
                  "sword_power_l1": (0, 9999, False, False), "sword_power_max": (0, 9999, False, False),
                  "sword_cooldown": (1, 10000, True, False), "brothers_mp": (0, 999, False, False),
                  "brothers_power_l1": (0, 9999, False, False), "brothers_power_max": (0, 9999, False, False),
                  "brothers_radius": (1, 10000, False, False), "faerie_cure_cooldown_1": (0.1, 3600, False, False),
                  "faerie_cure_cooldown_max": (0.1, 3600, False, False),
                  "faerie_heal_cooldown_1": (0.1, 3600, False, False),
                  "faerie_heal_cooldown_max": (0.1, 3600, False, False),
                  "faerie_heal_below": (0.01, 0.99, False, False), "faerie_heal_kind": (0, 255, True, False),
                  "faerie_heal_index": (0, 255, True, False), "faerie_cure_sound": (0, 65535, True, False),
                  "faerie_heal_sound": (0, 65535, True, False)},
}
RETIRED_FEATURES = {"refectio": "HOD_FEATURES", "arma-custos": "HOD_FEATURES", "shield-rod": "HOD_FEATURES",
                    "familiars": "HOD_FEATURES"}
RETIRED_PAIRED = {"refectio": (("wisp_rise_min", "wisp_rise_max"),)}
RETIRED_PAIRED_DEFAULTS = {"refectio": {"wisp_rise_min": 2.0, "wisp_rise_max": 3.0}}
RETIRED_DATA = {"shield-rod": ("shield-rod.dat",), "familiars": ("familiars.dat",)}
TEXTS = {"refectio": "the Refectio glyph's heal over time (retired test fixture)",
         "arma-custos": "the Arma Custos glyph's strength buff (retired test fixture)",
         "shield-rod": "Alucard's Shield Rod spells (retired test fixture)",
         "familiars": "Alucard's familiars (retired test fixture)"}


def install():
    hodmod.FEATURES.update(RETIRED_FEATURES)
    hodmod.HUB_SETTINGS.update(RETIRED_SETTINGS)
    hodmod.PAIRED_SETTINGS.update(RETIRED_PAIRED)
    hodmod.PAIRED_DEFAULTS.update(RETIRED_PAIRED_DEFAULTS)
    hodmod.FEATURE_DATA.update(RETIRED_DATA)
    caps = getattr(hodmod, "CAPABILITIES", None)
    if isinstance(caps, dict):
        caps.update(TEXTS)
