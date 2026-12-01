# Glyphs port: the proxy's settings files (for the Mod Loader recipe)

From the HoD proxy session, 2026-11-23. Source of truth: the header comment of `tools/hodproxy/glyphs.h`.

The features are `refectio` and `arma-custos` (HOD_FEATURES ids). Each reads one file, once, at its first cast:
`<HOD_FEATURE_DATA>\<id>\<id>.txt`, so `...\refectio\refectio.txt` and `...\arma-custos\arma-custos.txt`.

Format: UTF-8 text, LF or CRLF. `#` starts a comment line. One `key value` per line, where the value is a number.
An unknown key is logged and ignored. A UTF-8 BOM and indented comments are fine. A line with anything after the number is refused (logged). glyph_index, ticks and the item ids must be whole numbers. The key names are those of Dana's config, except that custos_items [188, 189] becomes custos_item_a and custos_item_b. If the file is missing, or a required key is missing or out of range, the
feature does nothing, and one log line names the reason.

## refectio.txt
| key | Dana's value | range | required |
|---|---|---|---|
| glyph_index | 8 | 0..255 | yes |
| ticks | 20 | 1..600 | yes |
| tick_seconds | 1.0 | 0.05..60 | yes |

The heal amounts are not settings. The total heal is the glyph's own power from the game's formula (82533878,
negative = heal), split into whole-HP ticks.

## arma-custos.txt
| key | Dana's value | range | required (default) |
|---|---|---|---|
| glyph_index | 9 | 0..255 | yes |
| seconds | 60 | 1..3600 | yes |
| str_level1 | 10 | 0..999 | yes |
| str_max | 25 | 0..999 | yes (the value at glyph level 9) |
| missing_hp_bonus | 1.5 | 0..10 | no (0) |
| custos_pair_multiplier | 1.5 | 0..10 | no (1) |
| custos_item_a | 188 | 0..65535 | no (none) |
| custos_item_b | 189 | 0..65535 | no (none) |
| mastery_every_seconds | 1.5 | 0.1..600 | no (1.5) |

The OoE art keys are not read yet; they come with the art drawing.

## Example (Dana's numbers)
```
# refectio.txt
glyph_index 8
ticks 20
tick_seconds 1.0
```

## Cast art (proxy commit 91091cf, 2026-11-23)
- Files the proxy looks for (game paths, served as new files under the base data root): data/opd/skill/rfx/p_rfx00.opd
  (refectio), data/opd/skill/acx/p_acx00.opd (arma-custos). Resource names tried: p_rfx00 / P_RFX00 / p_rfx00.opd / rfx00 (same for acx).
- At boot (hub Spec::when on each owner-draw hook 824476B8): hook installed only if the file is there (redirects::game_file) AND its
  frame count (opd section 3's u16) covers the layout: refectio max(ring_a0+ring_frames, ring_b0+ring_frames, fleck0+fleck_frames,
  smoke_band0+wisp_frames*smoke_bands) = 106 by default; arma max(ring_a0/b0+ring_frames, head0+max(head_loop)+1) = 15. Else one log line.
- New optional keys and ranges: as agreed (the glyphs.h header lists them). wisp_rise_max < wisp_rise_min = art refused (feature stays on).
- Log lines: "<id>: art <path> (N frames)", "<id>: no art (<path> is not there): nothing is drawn", "... has N frames, its layout needs M",
  "<id>: art requested (attempt k)", "<id>: art found as \"p_rfx00\"".
- Still to see in game: that 82486F58 loads a bare "data/..." path and the new rfx/acx folders through the redirects.
