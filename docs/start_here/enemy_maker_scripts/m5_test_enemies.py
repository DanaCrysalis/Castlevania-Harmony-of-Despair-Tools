"""Rebuild the test enemy DLL_M5atk (Snort art, attack box on the bite frame, touch off) with an attack box that
reaches the player: picture box (-20,17)-(20,32) = file x -46..-6 (it overlaps the body's front, where a player
stands when the AI bites). With "shots": DLL_M5sht at 0x86F00000 (shot module 0x86B00000) whose notice state spits ("spit": walls end, hits
end, 1.5 s, 3 px a frame) and whose rest lobs "slow" (passes walls and players, 4 s, 1 px a frame at 20 degrees).
The AI is DLL_M5atk's stored one (projects/enemymods/DLL_M5atk/own/own.json). A level for it: zz_test_m5_attack.json
with its custom enemy's own = {"name": "DLL_M5sht", "image_base": "0x86F00000", "shots": ["spit", "slow"]} and the
built AI. usage: python m5_test_enemies.py <root (the checkout or a test kit)> [shots]"""
import json, os, sys, tempfile
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
from hodlib.scratch import ownedit
from hodlib.scratch.selftest_m4 import snort_own

root = sys.argv[1]
shots = len(sys.argv) > 2 and sys.argv[2] == "shots"
old = json.load(open(os.path.join(r"C:\Users\<you>\Desktop\HoD Map Editor\projects\enemymods\DLL_M5atk\own\own.json")))
assets = tempfile.mkdtemp()
name, stem, base = ("DLL_M5sht", "m5sht", 0x86F00000) if shots else ("DLL_M5atk", "m5atk", 0x86E00000)
own = snort_own(assets, name=name, stem=stem, image_base=base)
own["frames"][9]["boxes"] = [[-3, 15, 40, 40], [-20, 17, 20, 32]]
own["attack_box"] = True
own["touch"] = False
ai = dict(old["ai"])
if shots:
    own["shots"] = [{"name": "spit", "anim": 2, "at": [24, -14], "life": 1.5, "walls": "end", "hit": "end"},
                    {"name": "slow", "anim": 0, "at": [24, -14], "life": 4, "walls": "pass", "hit": "pass"}]
    own["shot_base"] = "0x86B00000"
    ai["script"] = ai["script"].replace("    say \"!\"\n", "    say \"!\"\n    shoot \"spit\" speed 3 angle 0\n")
    ai["script"] = ai["script"].replace("state rest:\n    move stop\n    anim 0\n    wait 1\n",
                                        "state rest:\n    move stop\n    anim 0\n    shoot \"slow\" speed 1 angle 20\n    wait 1\n")
e = {"name": name, "own": own, "ai": ai, "portrait": None}
r = ownedit.build(e, profiles=("wrexxial",), assets=assets, root=root, check_stems=False)
print({k: v for k, v in r.items() if k in ("store", "xex", "functions", "built", "skipped", "box")})
