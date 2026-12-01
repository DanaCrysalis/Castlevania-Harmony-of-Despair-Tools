# Familiars port: the proxy's settings and data files (for the Mod Loader recipe)

From the HoD proxy session, 2026-11-23. Source of truth: the header comment of `tools/hodproxy/familiars.h`.
Feature id: `familiars`. Both files go in `<HOD_FEATURE_DATA>\familiars\`.

## 1. familiars.txt (settings, the glyphs format: `key number` lines, `#` comments, decimal point)

The five card item ids are **required**. They are the item ids of the appended soul rows (Dana's are 0x6E3 ghost,
0x6E2 bat, 0x6E4 faerie, 0x6E5 demon, 0x6E6 sword). Every other key is optional and defaults to Dana's
`config/alucard_familiars.json`.

| key | Dana | range |
|---|---|---|
| ghost_item, bat_item, faerie_item, demon_item, sword_item | 0x6E3 0x6E2 0x6E4 0x6E5 0x6E6 | 1..65535 whole (required) |
| max_copies | 9 (tiers) | 1..99 whole |
| search_x, search_y | 240, 144 (targeting) | 1..5000 |
| ghost_power_l1, ghost_power_max | 10, 40 | 0..9999 |
| ghost_steal_from | 7 (steal_from_index) | 0..98 whole |
| ghost_steal_max | 8 (steal_max_hp) | 0..999 |
| ghost_delay_scale | 0.5 | 0.05..10 |
| ghost_min_delay | 42 (min_delay_ticks) | 1..10000 whole |
| ghost_approach_divisor, ghost_approach_max | 24, 2.5 (approach_max_px) | 1..1000 / 0.1..100 |
| ghost_cling_share, ghost_cling_catch_up | 0.12, 3.5 (cling_catch_up_px) | 0.01..1 / 0.1..100 |
| ghost_cling_hold, ghost_cling_release | 16, 64 (_px) | 0..1000 |
| ghost_lost_grace | 60 (lost_grace_ticks) | 0..10000 whole |
| ghost_face_dead_zone | 6 (face_dead_zone_px) | 0..100 |
| bat_power_l1, bat_power_max, bat_cooldown | 8, 30, 50 (cooldown_ticks) | 0..9999 / 1..10000 whole |
| demon_power_l1, demon_power_max, demon_cooldown | 14, 48, 86 | same |
| sword_power_l1, sword_power_max, sword_cooldown | 12, 44, 66 | same |
| brothers_mp, brothers_power_l1, brothers_power_max, brothers_radius | 30, 20, 60, 800 (sword_brothers) | 0..999 / 0..9999 / 1..10000 |
| faerie_cure_cooldown_1, faerie_cure_cooldown_max | 12, 4 (cure_cooldown_s) | 0.1..3600 |
| faerie_heal_cooldown_1, faerie_heal_cooldown_max | 45, 20 (heal_cooldown_s) | 0.1..3600 |
| faerie_heal_below | 0.33 (heal_below_hp_share) | 0.01..0.99 |
| faerie_heal_kind, faerie_heal_index | 8, 2 (heal_spell_kind/index) | 0..255 whole |
| faerie_cure_sound, faerie_heal_sound | 0x885 (cure_line "healing"), 0x887 (heal_line "regeneration") | 0..65535 whole |

Dana's line names map to SotN sound ids: healing 0x885, potion 0x886, regeneration 0x887, oh_no 0x891.

## 2. familiars.dat (binary, made by the art recipe together with P_ARU_00.OPD; Dana's alucard_familiar_art.h)

```
char magic[8] = "HODFMD1\0"; u32 version = 1;
u32 ghost_first, ghost_orb, bat_first, demon_first, sword_first, sword_upgraded, sword_trail   (frame numbers in P_ARU_00)
u16 faerie_part_frame[126]    (kFaeriePartFrame)
u16 faerie_anim_start[46]     (kFaerieAnimStart; 0xFFFF = not extracted)
u32 step_count; step_count x { i16 ticks; i16 part }   (kFaerieSteps)
```

All little-endian and packed. The size must be exact, and every start must be below step_count, or the file is
refused.

## 3. Sound bank

The feature queues `D:\data\sound\SE_FAMILIAR.xsb` and `.xwb` itself at each stage (82590680 + 82590878). Serve both
as M1 new files at `data/sound/`. Cues are `SE_FM_%04X` of these SotN ids: 0x885 0x886 0x887 0x891 (Faerie),
0x8A3 0x8A4 0x8A5 (Demon), 0x8B2 0x8B3 0x8B6 (Sword voices), 0x672 0x6C6 0x6B0 0x64E 0x63F 0x69D 0x68E (effects).
That is Dana's 17-cue list.

## 4. Not in this feature

- **Nathan's hurt-record copy** (Dana's PublishHurtRecord) belongs to the Nathan port.
- **The card icon:** Dana's equip_card_icon, 6 hooks, shared with Nathan. It would be a separate `card-icon`
  feature and is not written yet. Until then, what Alucard's Enchanted slot icon shows is untested (probably none).
