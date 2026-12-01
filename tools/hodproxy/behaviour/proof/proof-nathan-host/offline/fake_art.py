"""A stand-in dss_art.json for engine.cmd (the real one is built from the player's DLC at Start: cotm-nathan-art), the
same synthetic tables test_dss.lua's mock uses. With it the real engine loads dss.lua's art-gated parts too (the shots,
the summon and step 6's drawing, among them hod.on("draw_body", ..., {filter = {character = ...}}): runner 18's load
failure, which engine.cmd without art never reached)."""


def fake_art():
    art = {"cast_slot": 35, "cast_seconds": 0.5, "mercury_slots": [], "mars_slots": [], "base_slots": {"1": 0, "2": 1},
           "walk_motions": [2]}
    for a in range(1, 11):
        art["mercury_slots"].append([100 + a * 10 + k for k in range(1, 7)])
        art["mars_slots"].append([200 + a, 210 + a, 220 + a])
    poses = {}
    for k in ("diana", "jupiter", "bomb", "blast", "bat", "bat_attack", "bat_fire", "impact", "crash_knife", "crash_axe",
              "crash_holy", "crash_cross", "crash_rock", "crash_bible", "crash_javelin"):
        poses[k] = [[5500, 5], [5501, 5]]
    poses["apollo_body"] = [[5533, 4], [5534, 4], [5535, 4], [5536, 6], [5537, 4]]
    for k in ("neptune_fire", "mars_body0", "mars_body1", "mars_body2", "mars_fire0", "mars_fire1", "mars_fire2"):
        poses[k] = [[5510, 5], [5511, 5]]
    poses["crash_body"] = [[5538, 1]]
    art["poses"] = poses
    art["all"] = {"poses": [[5641, 4], [5642, 4]], "sequences": [[0, 0, 0], [0, 2, 8]],
                  "fx": [[1] * 16 for _ in range(91)], "first": 5641, "end": 5643,
                  "bounds": [[-8, -12, 8, 4], [-8, -12, 8, 4]]}
    summon = {"enter": [[607, 7]], "float": [[611, 5]], "exit": [[615, 10]], "effects": [], "effect_frames": 448,
              "beam": 5108, "opacity": .75,
              "aura": [[5109, 2], [5110, 2], [5111, 2], [5112, 2], [5113, 4], [5114, 3], [5115, 7]],
              "aura_bounds": [[-16, -23, 16, 9] for _ in range(7)], "cores": [], "particles": [], "ticks": []}
    summon["particles"] = [[k // 3 % 3, 30, -35, 50, -25] for k in range(100)]
    for a in range(1, 11):
        summon["effects"].append(619 + (a - 1) * 449)
        summon["ticks"].append([[k, 1] if k < 100 else [0, 0] for k in range(448)])
        summon["cores"].append([[0, 0, 0, 256, 256] for _ in range(448)])
    art["summon"] = summon
    effects = [0] * 600
    effects[10] = 4000   # (frame 10's effect layer: Lua's effects[11])
    art["body"] = {"base_frames": 600, "tintable": [2, 10], "effects": effects,
                   "salamander": [5533, 5534, 5535, 5536, 5537, 5538], "all_body_first": 5700, "all_end": 5800,
                   "gold": 16, "white": 80, "costume": 96, "rows": [[1] for _ in range(130)],
                   "shield": [5600, 5601, 5602], "wind": [[[5650, 5651, 5652, 5653]] * 4 for _ in range(3)],
                   "wind_charge": [5660, 5661, 5662, 5663], "card_first": 5900}
    return art
