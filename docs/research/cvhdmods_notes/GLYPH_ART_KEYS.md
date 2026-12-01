# Glyph art: files and settings keys agreed with the HoD proxy session (2026-11-23)

Files (new files under the BASE data root, served by the redirects; byte-for-byte what Dana's tools write):
- Refectio: data/opd/skill/rfx/p_rfx00.opd + f_rfx00*.csr + c_rfx00.col (refectio_fx.py: OoE art with the ROM,
  else generated_art(): user Q4).
- Arma Custos: data/opd/skill/acx/p_acx00.opd + f_acx00*.csr + c_acx00.col (arma_custos.py ooe_art). No ROM = no art.
- Template: HoD skill/rbc/p_rbc08.opd. No "art" key: a missing p_*.opd = the proxy registers no draw hook.
- The recipe must refuse output whose frame layout differs from the numbers below.

New optional settings keys (defaults = Dana's; integers are whole numbers):

refectio:
  ring_frames 1..64 [6], ring_a0 0..255 [0], ring_b0 0..255 [6], wisp_frames 1..64 [8], fleck0 0..255 [20],
  fleck_frames 1..64 [6], smoke_band0 0..255 [26], smoke_bands 1..16 [10]
  ring_step_frames 0.25..60 [2], wisp_step_frames 0.25..60 [3], ring_b_delay_frames 0..120 [2],
  wisp_every_frames 0.25..60 [4]
  ring_offset_y -256..256 [-6], wisp_offset_y -256..256 [4], wisp_spread_x 0..128 [8], wisp_spread_y 0..128 [4]
  wisp_rise_min 0..32 [2], wisp_rise_max 0..32 [3] (max >= min, else refused), wisp_drift 0..16 [0.5]

arma-custos:
  ring_frames 1..64 [6], ring_a0 0..255 [0], ring_b0 0..255 [6], head0 0..255 [12]
  ring_step 0.25..60 [2], ring_b_delay 0..120 [4], head_step 0.25..60 [3]
  head_offset_x -256..256 [-20], head_offset_y -256..256 [-42], head_opacity 0..1 [0.75]
  head_loop_0..head_loop_11 0..15 each [0,1,0,1,0,1,2,1,0,1,0,1]

Proxy run-time check: every frame index the layout uses must be below the OPD's frame count, else no draw (logged once).
